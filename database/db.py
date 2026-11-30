from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from .models import Base

_engine: AsyncEngine | None = None
_factory: async_sessionmaker[AsyncSession] | None = None


async def init_db(database_url: str) -> None:
    """Подключается к БД и создаёт таблицы, если их ещё нет."""
    global _engine, _factory
    _engine = create_async_engine(database_url)
    _factory = async_sessionmaker(_engine, expire_on_commit=False)
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def session() -> AsyncSession:
    if _factory is None:
        raise RuntimeError("База данных не инициализирована: вызовите init_db()")
    return _factory()


async def close_db() -> None:
    if _engine is not None:
        await _engine.dispose()
