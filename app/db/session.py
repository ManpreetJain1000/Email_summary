"""Database session management and async engine configuration.

This module provides async SQLAlchemy engine setup and session factory
for dependency injection across the application.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

engine = create_async_engine(settings.DATABASE_URL, future=True, echo=False)
AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_db() -> AsyncSession:
    """Database session dependency for FastAPI.

    Yields:
        AsyncSession: An async SQLAlchemy session for database operations.
    """
    async with AsyncSessionLocal() as session:
        yield session
