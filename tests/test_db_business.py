from unittest.mock import AsyncMock

import pytest

from tests.db_support import connect_with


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
