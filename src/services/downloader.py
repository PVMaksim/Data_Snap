"""
Video downloader service using yt-dlp.
Downloads videos from YouTube and other supported platforms.
"""
import logging
import os
from pathlib import Path
from typing import Optional

import yt_dlp

from src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class DownloadError(Exception):
    """Custom exception for download errors."""
    pass


def download_youtube_video(url: str, output_dir: Optional[str] = None) -> str:
    """
    Download a video from YouTube using yt-dlp.

    Args:
        url: YouTube video URL (full or youtu.be short form)
        output_dir: Directory to save the video (default: media_dir from settings)

    Returns:
        Path to the downloaded video file

    Raises:
        DownloadError: If download fails
    """
    if output_dir is None:
        output_dir = settings.media_dir

    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # Configure yt-dlp options
    ydl_opts = {
        # Format: best video + audio, fallback to best available
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        # Output template
        "outtmpl": os.path.join(output_dir, "%(id)s.%(ext)s"),
        # Merge format to mp4
        "merge_output_format": "mp4",
        # Write description to .info.json file
        "writethumbnail": False,
        "writeinfojson": False,
        # Quiet mode (we'll log ourselves)
        "quiet": True,
        "no_warnings": True,
        # Extract audio info
        "extract_flat": False,
    }

    logger.info(f"Downloading video from: {url}")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Extract info first to get video ID
            info = ydl.extract_info(url, download=True)

            # Get the downloaded file path
            video_id = info.get("id", "unknown")
            video_path = os.path.join(output_dir, f"{video_id}.mp4")

            # Verify file exists
            if not os.path.exists(video_path):
                # Try to find the actual file (might have different extension)
                for f in Path(output_dir).glob(f"{video_id}.*"):
                    video_path = str(f)
                    break

            logger.info(f"Video downloaded successfully: {video_path}")
            return video_path

    except yt_dlp.utils.DownloadError as e:
        error_msg = f"Failed to download video: {str(e)}"
        logger.error(error_msg)
        raise DownloadError(error_msg)
    except Exception as e:
        error_msg = f"Unexpected error during download: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise DownloadError(error_msg)


def get_video_info(url: str) -> dict:
    """
    Get video information without downloading.

    Args:
        url: YouTube video URL

    Returns:
        Dictionary with video information (title, duration, uploader, etc.)

    Raises:
        DownloadError: If info extraction fails
    """
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": False,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "id": info.get("id", ""),
                "title": info.get("title", ""),
                "duration": info.get("duration", 0),  # in seconds
                "uploader": info.get("uploader", ""),
                "upload_date": info.get("upload_date", ""),
                "view_count": info.get("view_count", 0),
                "thumbnail": info.get("thumbnail", ""),
                "description": info.get("description", ""),
            }
    except Exception as e:
        error_msg = f"Failed to extract video info: {str(e)}"
        logger.error(error_msg)
        raise DownloadError(error_msg)


def is_youtube_url(url: str) -> bool:
    """
    Check if a URL is a valid YouTube URL.

    Supports:
    - https://www.youtube.com/watch?v=VIDEO_ID
    - https://youtube.com/watch?v=VIDEO_ID
    - https://youtu.be/VIDEO_ID
    """
    import re

    youtube_patterns = [
        r"(https?://)?(www\.)?youtube\.com/watch\?v=[\w-]+",
        r"(https?://)?(www\.)?youtu\.be/[\w-]+",
    ]

    for pattern in youtube_patterns:
        if re.match(pattern, url):
            return True
    return False


def validate_youtube_url(url: str) -> bool:
    """
    Validate YouTube URL by attempting to extract info.

    Args:
        url: YouTube URL to validate

    Returns:
        True if URL is valid and accessible, False otherwise
    """
    try:
        info = get_video_info(url)
        return bool(info.get("id"))
    except DownloadError:
        return False
