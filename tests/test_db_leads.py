import json
from unittest.mock import AsyncMock

from tests.db_support import connect_with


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
