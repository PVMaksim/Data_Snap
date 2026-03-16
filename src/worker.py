"""
Celery worker for asynchronous video processing.
Handles the full pipeline: download → transcribe → summarize.
"""
import logging
import os
from datetime import datetime
from pathlib import Path

from celery import Celery
from sqlalchemy import select, update

from src.config import get_settings
from src.database import async_session_maker, engine
from src.models import VideoTask, TaskStatus
from src.services.downloader import download_youtube_video, extract_audio_from_video as extract_audio_ffmpeg
from src.services.transcriber import transcribe_audio, cleanup_audio_file
from src.services.summarizer import summarize_text

logger = logging.getLogger(__name__)
settings = get_settings()

# ==============================================================================
# Celery configuration
# ==============================================================================
celery_app = Celery(
    "video_summary_bot",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.worker"],
)

# Celery settings
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.task_timeout_seconds,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)


# ==============================================================================
# Celery tasks
# ==============================================================================

@celery_app.task(bind=True, max_retries=0)
def process_video_task(
    self,
    task_id: str,
    source_url: str,
    source_type: str,
    summary_mode: str,
    original_filename: str | None = None,
):
    """
    Process a video task: download → extract audio → transcribe → summarize.

    This is the main Celery task that handles the full processing pipeline.

    Args:
        task_id: UUID of the VideoTask in database
        source_url: YouTube URL or file path
        source_type: "youtube" or "local"
        summary_mode: "short", "detailed", or "key_points"
        original_filename: Original filename for local uploads
    """
    logger.info(f"Starting task {task_id}: {source_type} - {summary_mode}")

    video_path = None
    audio_path = None

    try:
        # Update status: processing
        _update_task_status(task_id, TaskStatus.PROCESSING)

        # ==================================================================
        # Step 1: Download or locate video
        # ==================================================================
        if source_type == "youtube":
            logger.info(f"Downloading YouTube video: {source_url}")
            _update_task_status(task_id, TaskStatus.PROCESSING, status_detail="Downloading video...")
            video_path = download_youtube_video(source_url)
        elif source_type == "local":
            video_path = source_url
            logger.info(f"Using local video file: {video_path}")
        else:
            raise ValueError(f"Unknown source type: {source_type}")

        # ==================================================================
        # Step 2: Extract audio from video
        # ==================================================================
        logger.info("Extracting audio from video...")
        _update_task_status(task_id, TaskStatus.PROCESSING, status_detail="Extracting audio...")
        audio_path = extract_audio_ffmpeg(video_path)

        # ==================================================================
        # Step 3: Transcribe audio to text
        # ==================================================================
        logger.info("Transcribing audio...")
        _update_task_status(task_id, TaskStatus.TRANSCRIBING, status_detail="Transcribing audio...")
        detected_language, transcription = transcribe_audio(audio_path)

        # Save transcription to database
        _update_task_transcription(task_id, transcription, detected_language)

        # ==================================================================
        # Step 4: Generate summary
        # ==================================================================
        logger.info(f"Generating {summary_mode} summary...")
        _update_task_status(task_id, TaskStatus.SUMMARIZING, status_detail="Generating summary...")

        # Generate all three summary types
        summary_short = summarize_text(transcription, mode="short")
        summary_detailed = summarize_text(transcription, mode="detailed")
        summary_key_points = summarize_text(transcription, mode="key_points")

        # ==================================================================
        # Step 5: Save results and mark as completed
        # ==================================================================
        _update_task_completed(
            task_id,
            summary_short=summary_short,
            summary_detailed=summary_detailed,
            summary_key_points=summary_key_points,
        )

        logger.info(f"Task {task_id} completed successfully")

    except Exception as e:
        logger.error(f"Task {task_id} failed: {str(e)}", exc_info=True)
        _update_task_failed(task_id, str(e))
        raise  # Re-raise for Celery to mark as failed

    finally:
        # ==================================================================
        # Step 6: Cleanup temporary files
        # ==================================================================
        _cleanup_files(video_path, audio_path)


# ==============================================================================
# Database update helpers
# ==============================================================================

def _update_task_status(task_id: str, status: str, status_detail: str | None = None):
    """Update task status in database."""
    import asyncio

    async def _update():
        async with async_session_maker() as session:
            stmt = (
                update(VideoTask)
                .where(VideoTask.id == task_id)
                .values(
                    status=status,
                    processing_started_at=datetime.utcnow() if status == TaskStatus.PROCESSING else None,
                )
            )
            await session.execute(stmt)
            await session.commit()

    asyncio.run(_update())


def _update_task_transcription(task_id: str, transcription: str, detected_language: str):
    """Save transcription to database."""
    import asyncio

    async def _update():
        async with async_session_maker() as session:
            stmt = (
                update(VideoTask)
                .where(VideoTask.id == task_id)
                .values(
                    transcription=transcription,
                    detected_language=detected_language,
                )
            )
            await session.execute(stmt)
            await session.commit()

    asyncio.run(_update())


def _update_task_completed(
    task_id: str,
    summary_short: str,
    summary_detailed: str,
    summary_key_points: str,
):
    """Mark task as completed with summaries."""
    import asyncio

    async def _update():
        async with async_session_maker() as session:
            stmt = (
                update(VideoTask)
                .where(VideoTask.id == task_id)
                .values(
                    status=TaskStatus.COMPLETED,
                    summary_short=summary_short,
                    summary_detailed=summary_detailed,
                    summary_key_points=summary_key_points,
                    processing_completed_at=datetime.utcnow(),
                )
            )
            await session.execute(stmt)
            await session.commit()

    asyncio.run(_update())


def _update_task_failed(task_id: str, error_message: str):
    """Mark task as failed with error message."""
    import asyncio

    async def _update():
        async with async_session_maker() as session:
            stmt = (
                update(VideoTask)
                .where(VideoTask.id == task_id)
                .values(
                    status=TaskStatus.FAILED,
                    error_message=error_message,
                    processing_completed_at=datetime.utcnow(),
                )
            )
            await session.execute(stmt)
            await session.commit()

    asyncio.run(_update())


def _cleanup_files(video_path: str | None, audio_path: str | None):
    """Clean up temporary media files."""
    # Clean up audio file
    if audio_path and os.path.exists(audio_path):
        try:
            cleanup_audio_file(audio_path)
        except Exception as e:
            logger.warning(f"Failed to cleanup audio file {audio_path}: {e}")

    # Clean up video file (only for YouTube downloads, not local uploads)
    if video_path and os.path.exists(video_path):
        # Check if it's a downloaded file (in media_dir)
        if settings.media_dir in video_path:
            try:
                os.remove(video_path)
                logger.info(f"Cleaned up video file: {video_path}")
            except Exception as e:
                logger.warning(f"Failed to cleanup video file {video_path}: {e}")
