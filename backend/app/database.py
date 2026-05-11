# pattern: Repository / Unit of Work (via SQLAlchemy async session)
# why: keeps database I/O fully async, decouples domain logic from session lifecycle,
#      and makes sessions injectable as FastAPI dependencies for easy testing.
# ref: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings


class Base(DeclarativeBase):
    """Shared declarative base for all SQLAlchemy models."""
    pass


def _build_engine():
    settings = get_settings()
    return create_async_engine(
        settings.database_url,
        echo=False,           # set True locally for SQL logging
        pool_pre_ping=True,   # recycle stale connections
    )


engine = _build_engine()

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # avoids lazy-load errors after commit
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session per request."""
    async with AsyncSessionLocal() as session:
        yield session
