from tests.helpers import (
    CHAT_ID,
    OWNER_CHAT_ID,
    build_bot,
    button_payloads,
    callback_update,
    message_update,
)


async def test_admin_callback_shows_menu_for_owner() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin"))

    payloads = button_payloads(client.answers[0]["keyboard"])
    assert "admin:field:phone" in payloads
    assert "admin:price" in payloads
    assert "admin:leads" in payloads


async def test_admin_callback_denied_for_outsider() -> None:
    bot, _, client = build_bot(owner_chat_id=OWNER_CHAT_ID)

    await bot.handle_update(callback_update("admin"))

    assert client.answers[0]["text"] == "Команда доступна только владельцу."


async def test_admin_field_button_asks_value_and_saves() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    assert db.states[CHAT_ID]["state"] == "admin_set"
    assert "Телефон" in client.answers[0]["text"]

    await bot.handle_update(message_update("+7 111 222-33-44"))

    assert db.business_updates == [("phone", "+7 111 222-33-44")]
    assert db.states == {}
    assert "Сохранено." in client.messages[-1]["text"]


async def test_admin_field_dash_clears_value() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:website"))
    await bot.handle_update(message_update("-"))

    assert db.business_updates == [("website", "")]


async def test_admin_field_rejects_empty_name() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:name"))
    await bot.handle_update(message_update("   "))

    assert db.business_updates == []
    assert "не может быть пустым" in client.messages[-1]["text"]


async def test_admin_price_button_starts_add_wizard() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))

    assert db.states[CHAT_ID]["state"] == "admin_price_title"
    assert "Название услуги" in client.answers[0]["text"]


async def test_admin_price_wizard_adds_service() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))
    await bot.handle_update(message_update("Стрижка"))
    await bot.handle_update(message_update("1500"))
    await bot.handle_update(message_update("Коротко"))

    assert db.services == [
        {"id": 1, "title": "Стрижка", "price": "1500", "description": "Коротко"}
    ]
    assert "Услуга №1 добавлена." in client.messages[-1]["text"]


async def test_admin_exit_returns_to_client_card() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await db.set_state(CHAT_ID, "admin_set", {"field": "phone"})

    await bot.handle_update(callback_update("admin:exit"))

    assert db.states == {}
    assert "Тестовый бизнес" in client.answers[0]["text"]
    assert "price" in button_payloads(client.answers[0]["keyboard"])
