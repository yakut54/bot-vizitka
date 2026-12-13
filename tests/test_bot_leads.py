from tests.fake_database import FakeDatabase
from tests.helpers import CHAT_ID, OWNER_CHAT_ID, USER_ID, build_bot, message_update

LEAD = {
    "id": 3,
    "chat_id": CHAT_ID,
    "name": "Иван",
    "contact": "ivan@example.com",
    "question": "Стрижка",
    "status": "new",
    "created_at": None,
}


async def test_leads_lists_recent_requests() -> None:
    bot, _, client = build_bot(
        database=FakeDatabase(leads=[LEAD]),
        owner_chat_id=CHAT_ID,
    )

    await bot.handle_update(message_update("/leads"))

    text = client.messages[-1]["text"]
    assert "№3 [new] Иван" in text
    assert "Стрижка" in text


async def test_leads_reports_empty_list() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/leads"))

    assert client.messages[-1]["text"] == "Заявок пока нет."


async def test_lead_done_closes_request() -> None:
    bot, _, client = build_bot(
        database=FakeDatabase(leads=[LEAD]),
        owner_chat_id=CHAT_ID,
    )

    await bot.handle_update(message_update("/lead_done 3"))

    assert client.messages[-1]["text"] == "Заявка закрыта."


async def test_lead_done_requires_number() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/lead_done abc"))

    assert client.messages[-1]["text"] == "Формат: /lead_done <id>"


async def test_unknown_command_from_outsider() -> None:
    bot, _, client = build_bot(owner_chat_id=OWNER_CHAT_ID)

    await bot.handle_update(message_update("/leads"))

    assert client.messages[-1]["text"] == "Неизвестная команда. Напишите /start."


async def test_id_command_shows_chat_and_user() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(message_update("/id"))

    assert client.messages[-1]["text"] == f"chat_id: {CHAT_ID}\nuser_id: {USER_ID}"
