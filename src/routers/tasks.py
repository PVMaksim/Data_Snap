"""
API routes for video processing tasks.
"""
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query
from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import async_session_maker
from src.models import VideoTask, TaskStatus
from src.schemas import (
    CreateTaskResponse,
    TaskResponse,
    TaskListResponse,
    SummaryModeEnum,
    SourceTypeEnum,
)
from src.worker import process_video_task

logger = logging.getLogger(__name__)

router = APIRouter()


# ==============================================================================
# Helper functions
# ==============================================================================

async def get_task_by_id(task_id: str, session: AsyncSession) -> VideoTask | None:
    """Get a task by ID from database."""
    result = await session.execute(
        select(VideoTask).where(VideoTask.id == uuid.UUID(task_id))
    )
    return result.scalar_one_or_none()


# ==============================================================================
# API Endpoints
# ==============================================================================

@router.post("", response_model=CreateTaskResponse, status_code=202)
async def create_task(
    source: str = Form(..., description="YouTube URL or 'upload' for file upload"),
    source_type: SourceTypeEnum = Form(..., description="Type of source"),
    summary_mode: SummaryModeEnum = Form(default=SummaryModeEnum.SHORT),
    file: Optional[UploadFile] = File(None, description="Video file to upload"),
):
    """
    Create a new video processing task.

    - **source**: YouTube URL or "upload" for file upload
    - **source_type**: "youtube" or "local"
    - **summary_mode**: "short", "detailed", or "key_points"
    - **file**: Video file (MP4, MKV, AVI, MOV) for local uploads

    Returns task ID for status polling.
    """
    async with async_session_maker() as session:
        # Validate input
        if source_type == SourceTypeEnum.YOUTUBE:
            if not source.startswith(("http://", "https://")):
                raise HTTPException(status_code=400, detail="Invalid YouTube URL")
            video_path = source  # Will be downloaded by worker
        elif source_type == SourceTypeEnum.LOCAL:
            if not file:
                raise HTTPException(
                    status_code=400,
                    detail="File is required for local source type",
                )
            # Validate file extension
            allowed_extensions = {".mp4", ".mkv", ".avi", ".mov"}
            file_ext = Path(file.filename or "").suffix.lower()
            if file_ext not in allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}",
                )
            video_path = None  # Will be saved by worker
        else:
            raise HTTPException(status_code=400, detail="Invalid source type")

        # Create database record
        task = VideoTask(
            source_url=source if source_type == SourceTypeEnum.YOUTUBE else None,
            source_type=source_type.value,
            original_filename=file.filename if file else None,
            status=TaskStatus.PENDING,
        )

        session.add(task)
        await session.commit()
        await session.refresh(task)

        task_id = str(task.id)
        logger.info(f"Created task {task_id}")

        # Save uploaded file if present
        if file:
            from src.config import get_settings
            settings = get_settings()

            # Ensure media directory exists
            media_dir = Path(settings.media_dir)
            media_dir.mkdir(parents=True, exist_ok=True)

            # Save file with unique name
            file_uuid = uuid.uuid4()
            file_ext = Path(file.filename or "").suffix
            saved_filename = f"{file_uuid}{file_ext}"
            video_path = str(media_dir / saved_filename)

            # Update task with actual file path
            task.source_url = video_path
            await session.commit()

            # Write file to disk
            with open(video_path, "wb") as f:
                content = await file.read()
                f.write(content)

            logger.info(f"Saved uploaded file to {video_path}")

        # Queue Celery task
        process_video_task.delay(
            task_id=task_id,
            source_url=task.source_url,
            source_type=source_type.value,
            summary_mode=summary_mode.value,
            original_filename=file.filename if file else None,
        )

        return CreateTaskResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="Task created successfully. Processing will start shortly.",
            created_at=task.created_at.isoformat(),
        )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """
    Get task status and results by ID.

    Use this endpoint to poll for task completion.
    """
    async with async_session_maker() as session:
        task = await get_task_by_id(task_id, session)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return TaskResponse.model_validate(task)


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(default=None, description="Filter by status"),
):
    """
    List all tasks with pagination.

    - **page**: Page number (1-indexed)
    - **page_size**: Number of items per page (max 100)
    - **status**: Optional filter by status
    """
    async with async_session_maker() as session:
        # Build query
        query = select(VideoTask)

        if status:
            query = query.where(VideoTask.status == status)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.order_by(VideoTask.created_at.desc()).offset(offset).limit(page_size)

        result = await session.execute(query)
        tasks = result.scalars().all()

        return TaskListResponse(
            tasks=[TaskResponse.model_validate(t) for t in tasks],
            total=total,
            page=page,
            page_size=page_size,
        )


@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str):
    """
    Delete a task and its associated files.

    This removes the task record from the database.
    Temporary media files are cleaned up automatically.
    """
    async with async_session_maker() as session:
        task = await get_task_by_id(task_id, session)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        # Delete from database
        await session.execute(
            delete(VideoTask).where(VideoTask.id == uuid.UUID(task_id))
        )
        await session.commit()

        logger.info(f"Deleted task {task_id}")

        # Note: Media files cleanup could be added here if needed
