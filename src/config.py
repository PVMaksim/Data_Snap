"""
Configuration module for Video Summary Bot.
Loads all settings from environment variables using Pydantic Settings.
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ======================================================================
    # Application
    # ======================================================================
    environment: str = "development"
    secret_key: str = "change_this_to_a_random_secret_key_here"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    # ======================================================================
    # Database (PostgreSQL)
    # ======================================================================
    database_url: str

    # ======================================================================
    # Redis (Celery broker)
    # ======================================================================
    redis_url: str

    # ======================================================================
    # Groq API (primary LLM)
    # ======================================================================
    groq_api_key: str

    # ======================================================================
    # Anthropic API (fallback LLM, optional)
    # ======================================================================
    anthropic_api_key: str | None = None

    @property
    def has_anthropic_fallback(self) -> bool:
        """Check if Anthropic API key is configured."""
        return bool(self.anthropic_api_key and self.anthropic_api_key.strip())

    # ======================================================================
    # Whisper (transcription)
    # ======================================================================
    whisper_model: str = "base"

    @property
    def is_whisper_model_valid(self) -> bool:
        """Check if Whisper model is valid."""
        valid_models = {"tiny", "base", "small", "medium", "large"}
        return self.whisper_model.lower() in valid_models

    # ======================================================================
    # File limits
    # ======================================================================
    max_file_size_mb: int = 500

    @property
    def max_file_size_bytes(self) -> int:
        """Maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    # ======================================================================
    # Media storage
    # ======================================================================
    media_dir: str = "/app/media"

    # ======================================================================
    # Telegram notifications (optional)
    # ======================================================================
    bot_token: str | None = None
    admin_telegram_id: str | None = None

    @property
    def is_telegram_configured(self) -> bool:
        """Check if Telegram notifications are configured."""
        return bool(self.bot_token and self.admin_telegram_id)

    # ======================================================================
    # Task limits
    # ======================================================================
    task_timeout_seconds: int = 1800  # 30 minutes
    max_concurrent_tasks: int = 3


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Using lru_cache to avoid reloading settings on every request.
    """
    return Settings()
