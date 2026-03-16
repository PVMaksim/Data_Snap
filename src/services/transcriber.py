"""
Audio transcription service using Whisper.
Converts speech to text with automatic language detection.
"""
import logging
import os
import warnings
from pathlib import Path
from typing import Optional, Tuple

import whisper

from src.config import get_settings

# Suppress Whisper warnings
warnings.filterwarnings("ignore", category=FutureWarning)

logger = logging.getLogger(__name__)
settings = get_settings()


class TranscriptionError(Exception):
    """Custom exception for transcription errors."""
    pass


# Global model cache
_model_cache: dict[str, whisper.Whisper] = {}


def get_whisper_model(model_name: Optional[str] = None) -> whisper.Whisper:
    """
    Get or load Whisper model with caching.

    Args:
        model_name: Model name (tiny, base, small, medium, large)
                   Defaults to settings.whisper_model

    Returns:
        Loaded Whisper model
    """
    if model_name is None:
        model_name = settings.whisper_model

    model_name = model_name.lower()

    # Check cache
    if model_name in _model_cache:
        logger.debug(f"Using cached Whisper model: {model_name}")
        return _model_cache[model_name]

    # Load model
    logger.info(f"Loading Whisper model: {model_name}")
    try:
        model = whisper.load_model(model_name)
        _model_cache[model_name] = model
        logger.info(f"Whisper model loaded successfully: {model_name}")
        return model
    except Exception as e:
        error_msg = f"Failed to load Whisper model '{model_name}': {str(e)}"
        logger.error(error_msg)
        raise TranscriptionError(error_msg)


def transcribe_audio(
    audio_path: str,
    model_name: Optional[str] = None,
    language: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Transcribe audio file to text using Whisper.

    Args:
        audio_path: Path to the audio file
        model_name: Whisper model to use (default: from settings)
        language: Language code for transcription (default: auto-detect)

    Returns:
        Tuple of (detected_language, transcription_text)

    Raises:
        TranscriptionError: If transcription fails
    """
    # Validate audio file exists
    if not os.path.exists(audio_path):
        raise TranscriptionError(f"Audio file not found: {audio_path}")

    # Get model
    model = get_whisper_model(model_name)

    logger.info(f"Transcribing audio: {audio_path}")
    logger.info(f"Using Whisper model: {model_name or settings.whisper_model}")

    try:
        # Prepare transcription options
        options = {
            "task": "transcribe",  # Transcribe (not translate)
            "verbose": False,
        }

        # Add language if specified (otherwise auto-detect)
        if language:
            options["language"] = language

        # Transcribe
        result = model.transcribe(audio_path, **options)

        # Extract results
        detected_language = result.get("language", "unknown")
        transcription_text = result.get("text", "").strip()

        logger.info(f"Transcription completed. Language: {detected_language}")
        logger.info(f"Transcription length: {len(transcription_text)} characters")

        return detected_language, transcription_text

    except Exception as e:
        error_msg = f"Transcription failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TranscriptionError(error_msg)


def extract_audio_from_video(
    video_path: str,
    output_dir: Optional[str] = None,
) -> str:
    """
    Extract audio from video file using ffmpeg.

    Args:
        video_path: Path to the video file
        output_dir: Directory for output audio (default: same as video)

    Returns:
        Path to the extracted audio file (m4a format)

    Raises:
        TranscriptionError: If extraction fails
    """
    import subprocess

    if not os.path.exists(video_path):
        raise TranscriptionError(f"Video file not found: {video_path}")

    if output_dir is None:
        output_dir = os.path.dirname(video_path)

    # Generate output filename
    video_basename = Path(video_path).stem
    audio_path = os.path.join(output_dir, f"{video_basename}.m4a")

    logger.info(f"Extracting audio from: {video_path}")

    try:
        # FFmpeg command to extract audio
        # -vn: no video
        # -acodec libfdk_aac: AAC codec (good quality)
        # -b:a 192k: bitrate 192kbps
        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vn",
            "-acodec", "aac",
            "-b:a", "192k",
            "-y",  # Overwrite output file
            audio_path,
        ]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minutes timeout
        )

        if result.returncode != 0:
            raise TranscriptionError(f"FFmpeg error: {result.stderr}")

        if not os.path.exists(audio_path):
            raise TranscriptionError("Audio file was not created")

        logger.info(f"Audio extracted successfully: {audio_path}")
        return audio_path

    except subprocess.TimeoutExpired:
        error_msg = "FFmpeg extraction timed out"
        logger.error(error_msg)
        raise TranscriptionError(error_msg)
    except FileNotFoundError:
        error_msg = "FFmpeg not found. Please install ffmpeg."
        logger.error(error_msg)
        raise TranscriptionError(error_msg)
    except Exception as e:
        error_msg = f"Audio extraction failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise TranscriptionError(error_msg)


def cleanup_audio_file(audio_path: str) -> bool:
    """
    Remove temporary audio file.

    Args:
        audio_path: Path to the audio file to remove

    Returns:
        True if file was removed, False otherwise
    """
    try:
        if os.path.exists(audio_path):
            os.remove(audio_path)
            logger.info(f"Cleaned up audio file: {audio_path}")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to cleanup audio file: {e}")
        return False
