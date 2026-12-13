from unittest.mock import AsyncMock, patch

import pytest

from app.db import SCHEMA_STATEMENTS, Database
from tests.db_support import DATABASE_URL, connect_with


async def test_connect_uses_asyncpg_pool_factory_once() -> None:
    pool = AsyncMock()
    create_pool = AsyncMock(return_value=pool)

    with patch("app.db.connection.asyncpg.create_pool", new=create_pool):
        database = Database(DATABASE_URL)
        await database.connect()
        await database.connect()

    create_pool.assert_awaited_once_with(
        dsn=DATABASE_URL,
        min_size=1,
        max_size=5,
        command_timeout=5,
    )


async def test_connect_creates_schema() -> None:
    pool = AsyncMock()

    await connect_with(pool)

    assert pool.execute.await_count >= len(SCHEMA_STATEMENTS)
    executed = "\n".join(
        call.args[0] for call in pool.execute.await_args_list[: len(SCHEMA_STATEMENTS)]
    )
    for table in ("businesses", "services", "leads", "dialog_states", "max_updates"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in executed
    assert "UNIQUE NULLS NOT DISTINCT" in executed


async def test_connect_closes_pool_when_schema_fails() -> None:
    pool = AsyncMock()
    pool.execute.side_effect = RuntimeError("schema failed")

    with patch(
        "app.db.connection.asyncpg.create_pool",
        new=AsyncMock(return_value=pool),
    ):
        database = Database(DATABASE_URL)
        with pytest.raises(RuntimeError):
            await database.connect()

    pool.close.assert_awaited_once()

    with pytest.raises(RuntimeError):
        await database.ping()


async def test_ping_requires_connection() -> None:
    database = Database(DATABASE_URL)

    with pytest.raises(RuntimeError):
        await database.ping()


async def test_ping_queries_the_pool() -> None:
    pool = AsyncMock()
    pool.fetchval.return_value = 1

    database = await connect_with(pool)
    await database.ping()

    pool.fetchval.assert_awaited_once_with("SELECT 1")


async def test_close_closes_pool_and_resets_state() -> None:
    pool = AsyncMock()

    database = await connect_with(pool)
    await database.close()

    pool.close.assert_awaited_once()

    with pytest.raises(RuntimeError):
        await database.ping()
