from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings

engine = create_async_engine(settings.database_url, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with SessionLocal() as session:
        yield session


async def run_migrations(conn):
    """Apply incremental schema changes idempotently."""
    is_sqlite = settings.database_url.startswith("sqlite")
    if is_sqlite:
        try:
            await conn.execute(text("ALTER TABLE shipments ADD COLUMN delivery_status TEXT"))
        except Exception:
            pass
    else:
        await conn.execute(
            text(
                "ALTER TABLE shipments ADD COLUMN IF NOT EXISTS delivery_status text "
                "CHECK (delivery_status IN ('delivered', 'returned_refused'))"
            )
        )


async def init_db():
    from . import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await run_migrations(conn)
