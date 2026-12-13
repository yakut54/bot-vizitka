import json
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from app.db import SCHEMA_STATEMENTS, Database

DATABASE_URL = "postgresql://user:password@localhost:5432/database"

UPDATE: dict[str, Any] = {
    "update_type": "message_created",
    "timestamp": 1700000000000,
    "chat_id": 10,
    "message": {
        "sender": {"user_id": 20},
        "body": {"mid": "mid.1", "text": "Привет"},
    },
}

BOT_STARTED: dict[str, Any] = {
    "update_type": "bot_started",
    "timestamp": 5,
    "chat_id": 7,
    "user": {"user_id": 30},
}

CALLBACK: dict[str, Any] = {
    "update_type": "message_callback",
    "timestamp": 1700000000100,
    "message": {
        "sender": {"is_bot": True, "user_id": 1},
        "recipient": {"chat_id": 10, "chat_type": "dialog"},
        "body": {"mid": "mid.card", "text": "Моя визитка"},
    },
    "callback": {
        "callback_id": "cb-1",
        "payload": "price",
        "user": {"user_id": 20, "is_bot": False},
    },
}


async def connect_with(pool: AsyncMock) -> Database:
    with patch("app.db.asyncpg.create_pool", new=AsyncMock(return_value=pool)):
        database = Database(DATABASE_URL)
        await database.connect()
    return database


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


async def test_connect_creates_schema() -> None:
    pool = AsyncMock()

    await connect_with(pool)

    assert pool.execute.await_count == len(SCHEMA_STATEMENTS)
    executed = "\n".join(call.args[0] for call in pool.execute.await_args_list)
    for table in ("businesses", "services", "leads", "dialog_states", "max_updates"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in executed
    assert "UNIQUE NULLS NOT DISTINCT" in executed


async def test_connect_closes_pool_when_schema_fails() -> None:
    pool = AsyncMock()
    pool.execute.side_effect = RuntimeError("schema failed")

    with patch("app.db.asyncpg.create_pool", new=AsyncMock(return_value=pool)):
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


async def test_save_update_inserts_event() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "INSERT 0 1"

    database = await connect_with(pool)
    pool.execute.reset_mock()

    saved = await database.save_update(UPDATE)

    assert saved is True
    call = pool.execute.await_args
    assert call is not None
    assert "INSERT INTO max_updates" in call.args[0]
    assert call.args[1:7] == (
        "message_created",
        1700000000000,
        10,
        20,
        "mid.1",
        "Привет",
    )
    assert json.loads(call.args[7]) == UPDATE


async def test_save_update_extracts_bot_started_user() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "INSERT 0 1"

    database = await connect_with(pool)
    pool.execute.reset_mock()

    saved = await database.save_update(BOT_STARTED)

    assert saved is True
    call = pool.execute.await_args
    assert call is not None
    assert call.args[1:7] == ("bot_started", 5, 7, 30, None, None)


async def test_save_update_extracts_callback_user_and_chat() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "INSERT 0 1"

    database = await connect_with(pool)
    pool.execute.reset_mock()

    saved = await database.save_update(CALLBACK)

    assert saved is True
    call = pool.execute.await_args
    assert call is not None
    assert call.args[1:7] == (
        "message_callback",
        1700000000100,
        10,
        20,
        "mid.card",
        "Моя визитка",
    )


async def test_save_update_returns_false_for_duplicate() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "INSERT 0 0"

    database = await connect_with(pool)
    pool.execute.reset_mock()

    saved = await database.save_update(UPDATE)

    assert saved is False


async def test_save_update_requires_update_type() -> None:
    pool = AsyncMock()
    database = await connect_with(pool)

    with pytest.raises(ValueError):
        await database.save_update({"timestamp": 1})


async def test_save_update_requires_connection() -> None:
    database = Database(DATABASE_URL)

    with pytest.raises(RuntimeError):
        await database.save_update(UPDATE)


async def test_get_business_returns_row() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = {"name": "Бизнес", "description": "Описание"}

    database = await connect_with(pool)
    business = await database.get_business()

    assert business == {"name": "Бизнес", "description": "Описание"}
    assert "FROM businesses WHERE id = 1" in pool.fetchrow.await_args.args[0]


async def test_get_business_returns_empty_dict_without_row() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = None

    database = await connect_with(pool)

    assert await database.get_business() == {}


async def test_update_business_rejects_unknown_field() -> None:
    pool = AsyncMock()
    database = await connect_with(pool)

    with pytest.raises(ValueError):
        await database.update_business("password", "x")


async def test_update_business_updates_field() -> None:
    pool = AsyncMock()
    database = await connect_with(pool)

    await database.update_business("phone", "+7 111")

    call = pool.execute.await_args
    assert call is not None
    assert "UPDATE businesses SET phone = $1" in call.args[0]
    assert call.args[1] == "+7 111"


async def test_list_services() -> None:
    pool = AsyncMock()
    pool.fetch.return_value = [{"id": 1, "title": "Стрижка", "price": "", "description": ""}]

    database = await connect_with(pool)
    services = await database.list_services()

    assert services == [{"id": 1, "title": "Стрижка", "price": "", "description": ""}]
    assert "ORDER BY sort_order, id" in pool.fetch.await_args.args[0]


async def test_add_service_returns_id() -> None:
    pool = AsyncMock()
    pool.fetchval.return_value = 5

    database = await connect_with(pool)

    assert await database.add_service("Стрижка", "1500", "") == 5
    call = pool.fetchval.await_args
    assert call is not None
    assert call.args[1:] == ("Стрижка", "1500", "")


async def test_delete_service() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "DELETE 1"

    database = await connect_with(pool)
    deleted = await database.delete_service(5)

    assert deleted is True
    assert pool.execute.await_args.args[1] == 5


async def test_create_lead_returns_id() -> None:
    pool = AsyncMock()
    pool.fetchval.return_value = 3

    database = await connect_with(pool)

    assert await database.create_lead(10, 20, "Иван", "ivan", "Стрижка") == 3
    call = pool.fetchval.await_args
    assert call is not None
    assert call.args[1:] == (10, 20, "Иван", "ivan", "Стрижка")


async def test_list_leads_uses_limit() -> None:
    pool = AsyncMock()
    pool.fetch.return_value = [{"id": 1}]

    database = await connect_with(pool)
    leads = await database.list_leads(limit=3)

    assert leads == [{"id": 1}]
    assert pool.fetch.await_args.args[1] == 3


async def test_close_lead() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "UPDATE 1"

    database = await connect_with(pool)

    assert await database.close_lead(3) is True
    assert pool.execute.await_args.args[1] == 3


async def test_close_lead_returns_false_when_nothing_updated() -> None:
    pool = AsyncMock()
    pool.execute.return_value = "UPDATE 0"

    database = await connect_with(pool)

    assert await database.close_lead(3) is False


async def test_get_state_returns_none_without_row() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = None

    database = await connect_with(pool)

    assert await database.get_state(10) is None


async def test_get_state_parses_jsonb_dict() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = {"state": "lead_name", "payload": {"name": "Иван"}}

    database = await connect_with(pool)

    assert await database.get_state(10) == {
        "state": "lead_name",
        "payload": {"name": "Иван"},
    }


async def test_get_state_parses_jsonb_string() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = {"state": "lead_name", "payload": '{"name": "Иван"}'}

    database = await connect_with(pool)

    assert await database.get_state(10) == {
        "state": "lead_name",
        "payload": {"name": "Иван"},
    }


async def test_get_state_handles_invalid_payload() -> None:
    pool = AsyncMock()
    pool.fetchrow.return_value = {"state": "lead_name", "payload": "not json"}

    database = await connect_with(pool)

    assert await database.get_state(10) == {"state": "lead_name", "payload": {}}


async def test_set_state_upserts_payload() -> None:
    pool = AsyncMock()
    database = await connect_with(pool)

    await database.set_state(10, "lead_name", {"name": "Иван"})

    call = pool.execute.await_args
    assert call is not None
    assert "ON CONFLICT (chat_id) DO UPDATE" in call.args[0]
    assert call.args[1] == 10
    assert call.args[2] == "lead_name"
    assert json.loads(call.args[3]) == {"name": "Иван"}


async def test_clear_state_deletes_row() -> None:
    pool = AsyncMock()
    database = await connect_with(pool)

    await database.clear_state(10)

    assert pool.execute.await_args.args[1] == 10
