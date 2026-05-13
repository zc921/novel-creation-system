import os
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Register SQLite compilation rules for PostgreSQL-specific types
from sqlalchemy.ext.compiler import compiles

@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

@compiles(PG_UUID, "sqlite")
def _compile_uuid_sqlite(element, compiler, **kw):
    return "VARCHAR"


sqlite_url = "sqlite+aiosqlite:///novel_creation.db"

pg_engine = create_async_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_pre_ping=True,
)

sqlite_engine = create_async_engine(sqlite_url, echo=False)

engine = pg_engine
_is_sqlite = False

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    global engine, async_session_factory, _is_sqlite
    try:
        async with pg_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        engine = pg_engine
        _is_sqlite = False
        logger.info("database_connected", url=str(pg_engine.url).replace("***", "***"))
    except Exception as e:
        logger.warning("postgres_failed_using_sqlite", error=str(e))
        engine = sqlite_engine
        _is_sqlite = True
        async with sqlite_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("sqlite_ready", url="novel_creation.db")

    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def close_db() -> None:
    global engine
    if engine:
        await engine.dispose()
