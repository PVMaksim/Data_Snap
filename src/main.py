"""
Video Summary Bot — FastAPI Application.
Main entry point for the backend API.
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from src.config import get_settings
from src.database import init_db
from src.routers import tasks

# ==============================================================================
# Logging configuration
# ==============================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

# ==============================================================================
# Telegram error notification
# ==============================================================================
async def notify_telegram_error(error: str, context: str = "") -> None:
    """Send error notification to developer via Telegram."""
    if not settings.is_telegram_configured:
        return

    import httpx

    bot_token = settings.bot_token
    admin_id = settings.admin_telegram_id
    text = f"🔴 <b>Ошибка бота</b>\n<code>{context}</code>\n\n<pre>{error[:3000]}</pre>"

    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={
                    "chat_id": admin_id,
                    "text": text,
                    "parse_mode": "HTML",
                },
                timeout=10,
            )
        logger.info("Telegram notification sent")
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}")


# ==============================================================================
# Global exception handler
# ==============================================================================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle all unhandled exceptions and notify developer."""
    error_msg = f"{type(exc).__name__}: {str(exc)}"
    logger.error(f"Unhandled exception: {error_msg}", exc_info=True)

    # Notify developer via Telegram
    await notify_telegram_error(error_msg, context=f"URL: {request.url}")

    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )


# ==============================================================================
# Lifespan context manager
# ==============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events (startup/shutdown)."""
    # Startup
    logger.info("Starting Video Summary Bot...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Whisper model: {settings.whisper_model}")
    logger.info(f"Telegram notifications: {'enabled' if settings.is_telegram_configured else 'disabled'}")

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Ensure media directory exists
    Path(settings.media_dir).mkdir(parents=True, exist_ok=True)
    logger.info(f"Media directory: {settings.media_dir}")

    yield

    # Shutdown
    logger.info("Shutting down Video Summary Bot...")


# ==============================================================================
# FastAPI application
# ==============================================================================
app = FastAPI(
    title="Video Summary Bot",
    description="Веб-сервис для автоматического пересказа YouTube-видео и загруженных файлов",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware (для локальной разработки)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if not settings.is_production else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================================================================
# Static files and frontend
# ==============================================================================
# Mount frontend static files
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")


@app.get("/")
async def root():
    """Serve the main frontend page."""
    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "Video Summary Bot API", "docs": "/docs"}


# ==============================================================================
# API Routes
# ==============================================================================
app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"])


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "environment": settings.environment,
        "whisper_model": settings.whisper_model,
    }
