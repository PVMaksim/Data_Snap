"""
Pydantic schemas for API request/response validation.
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl


class TaskStatusEnum(str, Enum):
    """Task status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


class SummaryModeEnum(str, Enum):
    """Summary mode enumeration."""
    SHORT = "short"
    DETAILED = "detailed"
    KEY_POINTS = "key_points"


class SourceTypeEnum(str, Enum):
    """Source type enumeration."""
    YOUTUBE = "youtube"
    LOCAL = "local"


# ==============================================================================
# Request schemas
# ==============================================================================
class CreateTaskRequest(BaseModel):
    """Request schema for creating a new task."""
    source: str = Field(..., description="YouTube URL or file identifier")
    source_type: SourceTypeEnum = Field(..., description="Type of source")
    summary_mode: SummaryModeEnum = Field(
        default=SummaryModeEnum.SHORT,
        description="Desired summary mode",
    )


class CreateTaskUploadRequest(BaseModel):
    """Request schema for file upload metadata."""
    filename: str = Field(..., description="Original filename")
    summary_mode: SummaryModeEnum = Field(
        default=SummaryModeEnum.SHORT,
        description="Desired summary mode",
    )


# ==============================================================================
# Response schemas
# ==============================================================================
class TaskResponse(BaseModel):
    """Response schema for task information."""
    task_id: str
    status: TaskStatusEnum
    source_url: Optional[str] = None
    source_type: SourceTypeEnum
    original_filename: Optional[str] = None
    detected_language: Optional[str] = None
    summary: Optional[str] = None
    transcription: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str
    processing_completed_at: Optional[str] = None

    model_config = {"from_attributes": True}


class CreateTaskResponse(BaseModel):
    """Response schema after creating a task."""
    task_id: str
    status: TaskStatusEnum
    message: str = "Task created successfully"
    created_at: str


class TaskListResponse(BaseModel):
    """Response schema for listing tasks."""
    tasks: list[TaskResponse]
    total: int
    page: int
    page_size: int


class HealthResponse(BaseModel):
    """Response schema for health check."""
    status: str
    environment: str
    whisper_model: str


# ==============================================================================
# Error schemas
# ==============================================================================
class ErrorResponse(BaseModel):
    """Response schema for errors."""
    detail: str
    error_code: Optional[str] = None
