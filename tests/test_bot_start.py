from tests.helpers import CHAT_ID, build_bot, button_payloads, message_update


async def test_bot_started_sends_card_with_menu() -> None:
    bot, _, client = build_bot()

    await bot.handle_update({"update_type": "bot_started", "chat_id": CHAT_ID})

    assert len(client.messages) == 1
    sent = client.messages[0]
    assert sent["chat_id"] == CHAT_ID
    assert "Тестовый бизнес" in sent["text"]
    assert button_payloads(sent["keyboard"]) == ["price", "contacts", "route", "lead"]
    assert sent["keyboard"]["payload"]["buttons"][2][0]["type"] == "link"


async def test_start_message_sends_card() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_name")

    await bot.handle_update(message_update("/start"))

    assert len(client.messages) == 1
    assert "Тестовый бизнес" in client.messages[0]["text"]
    assert db.states == {}


async def test_update_without_chat_id_is_ignored() -> None:
    bot, _, client = build_bot()

    await bot.handle_update({"update_type": "bot_started"})

    assert client.messages == []


async def test_message_from_bot_is_ignored() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(message_update("Привет", is_bot=True))

    assert client.messages == []
