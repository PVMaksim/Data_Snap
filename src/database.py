"""
Database connection and session management.
Uses SQLAlchemy with asyncpg for asynchronous PostgreSQL access.
"""
import logging
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ==============================================================================
# Engine configuration
# ==============================================================================
engine = create_async_engine(
    settings.database_url,
    echo=not settings.is_production,  # Log SQL queries in development
    pool_pre_ping=True,  # Verify connections before use
    pool_size=10,
    max_overflow=20,
)

# Session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ==============================================================================
# Base class for models
# ==============================================================================
class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


# ==============================================================================
# Database initialization
# ==============================================================================
async def init_db() -> None:
    """
    Initialize database tables.
    Creates all tables defined in models.py if they don't exist.
    """
    from src.models import VideoTask  # Import models to register them with Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("Database tables created successfully")


# ==============================================================================
# Dependency for getting database session
# ==============================================================================
async def get_db() -> AsyncSession:
    """
    Dependency that provides a database session.
    Usage: async with get_db() as session: ...
    """
    async with async_session_maker() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ==============================================================================
# Context manager for database sessions
# ==============================================================================
class DatabaseSession:
    """Context manager for database sessions."""

    def __init__(self):
        self.session: AsyncSession | None = None

    async def __aenter__(self) -> AsyncSession:
        self.session = async_session_maker()
        return self.session

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self.session.rollback()
        await self.session.close()
