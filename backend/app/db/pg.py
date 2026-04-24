from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.core.config import settings

_pool: AsyncConnectionPool | None = None
_lock = asyncio.Lock()


def postgres_dsn(url: str | None = None) -> str:
    raw = (url or settings.database_url).strip()
    if raw.startswith("sqlite"):
        raise RuntimeError(
            "SQLite is not supported. Set DATABASE_URL to a PostgreSQL DSN, "
            "e.g. postgresql://tickets:tickets@127.0.0.1:5432/tickets"
        )
    for prefix in (
        "postgresql+psycopg://",
        "postgresql+asyncpg://",
        "postgres+psycopg://",
    ):
        if raw.startswith(prefix):
            return "postgresql://" + raw.split("://", 1)[1]
    return raw


async def get_pool() -> AsyncConnectionPool:
    global _pool
    async with _lock:
        if _pool is None:
            _pool = AsyncConnectionPool(
                conninfo=postgres_dsn(),
                min_size=1,
                max_size=8,
                open=False,
                kwargs={"row_factory": dict_row},
            )
            await _pool.open()
        return _pool


async def close_pool() -> None:
    global _pool
    async with _lock:
        if _pool is not None:
            await _pool.close()
            _pool = None


async def get_connection() -> AsyncIterator[AsyncConnection]:
    pool = await get_pool()
    async with pool.connection() as conn:
        yield conn
