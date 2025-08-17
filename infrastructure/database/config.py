"""Database configuration and setup."""

from sqlalchemy.ext.asyncio import create_async_engine as _create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.ext.asyncio import AsyncEngine

from config import settings


def get_database_url() -> str:
    """Get the database URL from settings."""
    return settings.database_url


def create_async_engine(database_url: str = None) -> AsyncEngine:
    """Create async SQLAlchemy engine."""
    url = database_url or get_database_url()
    
    return _create_async_engine(
        url,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=20,
        max_overflow=0,
        future=True
    )


def get_session_factory(engine: AsyncEngine = None) -> async_sessionmaker[AsyncSession]:
    """Get async session factory."""
    if engine is None:
        engine = create_async_engine()
    
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=True,
        autocommit=False
    )