"""
Async database engine and session management.
Uses SQLAlchemy 2.0 async with asyncpg driver.
"""
import logging
import time
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

from src.config import get_settings

logger = logging.getLogger(__name__)

_engine = None
_async_session_factory = None


def _get_engine():
    """Lazily create the async engine."""
    global _engine
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url,
            pool_size=10,
            max_overflow=20,
            echo=settings.debug,
        )
    return _engine


def _get_session_factory():
    """Lazily create the session factory."""
    global _async_session_factory
    if _async_session_factory is None:
        _async_session_factory = sessionmaker(
            _get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _async_session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session."""
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def check_db_health() -> dict:
    """
    Check database connectivity by executing SELECT 1.
    Returns dict with status, latency_ms, and optional message.
    """
    try:
        factory = _get_session_factory()
        start = time.monotonic()
        async with factory() as session:
            await session.execute(text("SELECT 1"))
        latency_ms = (time.monotonic() - start) * 1000
        return {
            "status": "healthy",
            "latency_ms": round(latency_ms, 2),
        }
    except Exception as e:
        logger.error("Database health check failed: %s", str(e))
        return {
            "status": "unhealthy",
            "message": str(e),
        }
