"""
SQLAlchemy models for Video Summary Bot.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Integer, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from src.database import Base


class TaskStatus:
    """Task status constants."""
    PENDING = "pending"
    PROCESSING = "processing"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


TASK_STATUS_CHOICES = [
    TaskStatus.PENDING,
    TaskStatus.PROCESSING,
    TaskStatus.TRANSCRIBING,
    TaskStatus.SUMMARIZING,
    TaskStatus.COMPLETED,
    TaskStatus.FAILED,
]


class VideoTask(Base):
    """
    Model representing a video processing task.
    Stores information about video source, processing status, and results.
    """
    __tablename__ = "video_tasks"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Status
    status = Column(
        SQLEnum(*TASK_STATUS_CHOICES, name="task_status"),
        nullable=False,
        default=TaskStatus.PENDING,
    )

    # Source information
    source_url = Column(Text, nullable=True)  # YouTube URL or file path
    source_type = Column(String(20), nullable=False)  # "youtube" or "local"
    original_filename = Column(String(255), nullable=True)

    # File paths
    audio_path = Column(Text, nullable=True)  # Path to temporary audio file

    # Processing results
    transcription = Column(Text, nullable=True)  # Full transcription text
    summary_short = Column(Text, nullable=True)  # Short summary (3-5 sentences)
    summary_detailed = Column(Text, nullable=True)  # Detailed summary with bullet points
    summary_key_points = Column(Text, nullable=True)  # Key points list

    # Language detection
    detected_language = Column(String(10), nullable=True)

    # Error handling
    error_message = Column(Text, nullable=True)

    # Timestamps
    processing_started_at = Column(DateTime(timezone=True), nullable=True)
    processing_completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<VideoTask(id={self.id}, status={self.status})>"

    def to_dict(self) -> dict:
        """Convert model to dictionary for API responses."""
        return {
            "task_id": str(self.id),
            "status": self.status,
            "source_url": self.source_url,
            "source_type": self.source_type,
            "original_filename": self.original_filename,
            "detected_language": self.detected_language,
            "summary": self._get_summary(),
            "transcription": self.transcription,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "processing_completed_at": (
                self.processing_completed_at.isoformat()
                if self.processing_completed_at
                else None
            ),
        }

    def _get_summary(self) -> str | None:
        """Get the appropriate summary based on what's available."""
        # Return the most detailed summary available
        return self.summary_detailed or self.summary_short or self.summary_key_points
