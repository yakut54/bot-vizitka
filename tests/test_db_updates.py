import json
from typing import Any
from unittest.mock import AsyncMock

import pytest

from app.db import Database
from tests.db_support import DATABASE_URL, connect_with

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
