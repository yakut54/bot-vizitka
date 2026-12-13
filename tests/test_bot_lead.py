from tests.helpers import (
    CHAT_ID,
    OWNER_CHAT_ID,
    USER_ID,
    build_bot,
    button_payloads,
    callback_update,
    message_update,
)


async def test_lead_callback_starts_dialog() -> None:
    bot, db, client = build_bot()

    await bot.handle_update(callback_update("lead"))

    assert db.states[CHAT_ID]["state"] == "lead_name"
    assert "Как к вам обращаться" in client.answers[0]["text"]
    assert button_payloads(client.answers[0]["keyboard"]) == ["cancel"]


async def test_lead_flow_creates_lead_and_notifies_owner() -> None:
    bot, db, client = build_bot(owner_chat_id=OWNER_CHAT_ID)
    await bot.handle_update(callback_update("lead"))

    await bot.handle_update(message_update("Иван"))
    assert db.states[CHAT_ID]["state"] == "lead_contact"

    await bot.handle_update(message_update("ivan@example.com"))
    assert db.states[CHAT_ID]["state"] == "lead_question"

    await bot.handle_update(message_update("Хочу записаться на стрижку"))

    assert db.states == {}
    assert db.created_leads == [
        {
            "id": 1,
            "chat_id": CHAT_ID,
            "user_id": USER_ID,
            "name": "Иван",
            "contact": "ivan@example.com",
            "question": "Хочу записаться на стрижку",
            "status": "new",
        }
    ]
    client_messages = [item["text"] for item in client.messages if item["chat_id"] == CHAT_ID]
    assert any("Заявка №1 принята" in text for text in client_messages)
    owner_messages = [item for item in client.messages if item["chat_id"] == OWNER_CHAT_ID]
    assert len(owner_messages) == 1
    assert "Новая заявка №1" in owner_messages[0]["text"]


async def test_lead_flow_without_owner_does_not_notify() -> None:
    bot, db, client = build_bot()
    await bot.handle_update(callback_update("lead"))
    await bot.handle_update(message_update("Иван"))
    await bot.handle_update(message_update("+7 900 111-22-33"))

    await bot.handle_update(message_update("Вопрос"))

    assert len(db.created_leads) == 1
    assert {item["chat_id"] for item in client.messages} == {CHAT_ID}


async def test_lead_name_too_long_reasks() -> None:
    bot, db, client = build_bot()
    await bot.handle_update(callback_update("lead"))

    await bot.handle_update(message_update("я" * 101))

    assert db.states[CHAT_ID]["state"] == "lead_name"
    assert "не длиннее 100 символов" in client.messages[-1]["text"]


async def test_lead_contact_too_long_reasks() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_contact", {"name": "Иван"})

    await bot.handle_update(message_update("я" * 101))

    assert db.states[CHAT_ID]["state"] == "lead_contact"
    assert "не длиннее 100 символов" in client.messages[-1]["text"]


async def test_lead_question_too_long_reasks() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_question", {"name": "Иван", "contact": "ivan"})

    await bot.handle_update(message_update("я" * 2001))

    assert db.states[CHAT_ID]["state"] == "lead_question"
    assert "не длиннее 2000 символов" in client.messages[-1]["text"]


async def test_empty_text_during_lead_reasks() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_name")

    await bot.handle_update(message_update("   "))

    assert db.states[CHAT_ID]["state"] == "lead_name"
    assert client.messages[-1]["text"] == "Пожалуйста, отправьте ответ текстом."


async def test_cancel_callback_clears_state_and_shows_card() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_name")

    await bot.handle_update(callback_update("cancel"))

    assert db.states == {}
    assert "Тестовый бизнес" in client.answers[0]["text"]
