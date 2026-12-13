from typing import Any

from app.bot import BotService
from tests.fake_client import FakeClient
from tests.fake_database import FakeDatabase

CHAT_ID = 10
USER_ID = 20
OWNER_CHAT_ID = 999


def build_bot(
    database: FakeDatabase | None = None,
    client: FakeClient | None = None,
    owner_chat_id: int = 0,
) -> tuple[BotService, FakeDatabase, FakeClient]:
    db = database or FakeDatabase()
    max_client = client or FakeClient()
    bot = BotService(
        database=db,  # type: ignore[arg-type]
        client=max_client,  # type: ignore[arg-type]
        owner_chat_id=owner_chat_id,
    )
    return bot, db, max_client


def message_update(
    text: str,
    chat_id: int = CHAT_ID,
    user_id: int = USER_ID,
    is_bot: bool = False,
) -> dict[str, Any]:
    return {
        "update_type": "message_created",
        "timestamp": 1,
        "chat_id": chat_id,
        "message": {
            "sender": {"user_id": user_id, "is_bot": is_bot},
            "body": {"mid": "mid.1", "text": text},
        },
    }


def callback_update(
    payload: str,
    chat_id: int = CHAT_ID,
    callback_id: str = "cb-1",
    mid: str = "mid.screen",
) -> dict[str, Any]:
    return {
        "update_type": "message_callback",
        "timestamp": 2,
        "chat_id": chat_id,
        "message": {"body": {"mid": mid, "text": "Экран"}},
        "callback": {
            "callback_id": callback_id,
            "payload": payload,
            "user": {"user_id": USER_ID},
        },
    }


def button_payloads(keyboard: dict[str, Any] | None) -> list[str]:
    if keyboard is None:
        return []
    return [
        button["payload"]
        for row in keyboard["payload"]["buttons"]
        for button in row
        if "payload" in button
    ]
