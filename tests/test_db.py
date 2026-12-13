from unittest.mock import AsyncMock, patch

import pytest

from app.db import Database

DATABASE_URL = "postgresql://user:password@localhost:5432/database"


async def test_connect_uses_asyncpg_pool_factory_once() -> None:
    pool = AsyncMock()
    create_pool = AsyncMock(return_value=pool)

    with patch("app.db.asyncpg.create_pool", new=create_pool):
        database = Database(DATABASE_URL)
        await database.connect()
        await database.connect()

    create_pool.assert_awaited_once_with(
        dsn=DATABASE_URL,
        min_size=1,
        max_size=5,
        command_timeout=5,
    )


async def test_ping_requires_connection() -> None:
    database = Database(DATABASE_URL)

    with pytest.raises(RuntimeError):
        await database.ping()


async def test_ping_queries_the_pool() -> None:
    pool = AsyncMock()
    pool.fetchval.return_value = 1

    with patch("app.db.asyncpg.create_pool", new=AsyncMock(return_value=pool)):
        database = Database(DATABASE_URL)
        await database.connect()
        await database.ping()

    pool.fetchval.assert_awaited_once_with("SELECT 1")


async def test_close_closes_pool_and_resets_state() -> None:
    pool = AsyncMock()

    with patch("app.db.asyncpg.create_pool", new=AsyncMock(return_value=pool)):
        database = Database(DATABASE_URL)
        await database.connect()
        await database.close()

    pool.close.assert_awaited_once()

    with pytest.raises(RuntimeError):
        await database.ping()
