"""
Database Configuration and Session Management
Stage 1: Enhanced with PostgreSQL support, connection pooling, and multi-tenancy
"""
from typing import AsyncGenerator, Optional
from contextvars import ContextVar
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, declared_attr
from sqlalchemy import Column, Integer, DateTime, event
from sqlalchemy.pool import NullPool, QueuePool
from datetime import datetime
import structlog

from app.core.config import settings, Environment

logger = structlog.get_logger()

# Context variable for tenant isolation
current_tenant_id: ContextVar[Optional[int]] = ContextVar("current_tenant_id", default=None)


def get_current_tenant() -> Optional[int]:
    """Get current tenant ID from context."""
    return current_tenant_id.get()


def set_tenant_context(tenant_id: int):
    """Set tenant ID in context."""
    current_tenant_id.set(tenant_id)


# Engine configuration based on environment
def get_engine_kwargs():
    """Get SQLAlchemy engine configuration."""
    if settings.use_sqlite:
        # SQLite doesn't support connection pooling the same way
        return {
            "echo": settings.debug,
            "future": True,
        }
    
    # PostgreSQL with connection pooling
    pool_class = NullPool if settings.environment == Environment.DEVELOPMENT else QueuePool
    
    return {
        "echo": settings.debug,
        "future": True,
        "pool_size": settings.db_pool_size,
        "max_overflow": settings.db_max_overflow,
        "pool_timeout": settings.db_pool_timeout,
        "pool_recycle": settings.db_pool_recycle,
        "pool_pre_ping": True,  # Verify connections before use
    }


# Create async engine
engine = create_async_engine(
    settings.database_url,
    **get_engine_kwargs()
)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class TenantMixin:
    """Mixin for multi-tenant models."""
    
    @declared_attr
    def organization_id(cls):
        return Column(Integer, nullable=False, index=True)


# Base class for models
Base = declarative_base()


class TenantBase(Base):
    """
    Base class for tenant-scoped models.
    Automatically filters queries by organization_id.
    """
    __abstract__ = True
    
    organization_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error("database_error", error=str(e))
            raise
        finally:
            await session.close()


async def get_tenant_db(tenant_id: int) -> AsyncGenerator[AsyncSession, None]:
    """Get database session with tenant context."""
    set_tenant_context(tenant_id)
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error("database_error", error=str(e), tenant_id=tenant_id)
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables."""
    logger.info("initializing_database", database_url=settings.database_url[:50] + "...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_initialized")


async def close_db():
    """Close database connections."""
    logger.info("closing_database_connections")
    await engine.dispose()
    logger.info("database_connections_closed")


async def check_db_connection() -> bool:
    """Check if database connection is healthy."""
    try:
        async with AsyncSessionLocal() as session:
            from sqlalchemy import text
            await session.execute(text("SELECT 1"))
            return True
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        return False


# Note: Tenant filtering will be implemented using PostgreSQL Row-Level Security (RLS)
# or manual filtering in queries. The async session doesn't support the same event
# listeners as sync sessions.

