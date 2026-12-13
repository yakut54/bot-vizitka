from tests.fake_database import FakeDatabase
from tests.helpers import CHAT_ID, OWNER_CHAT_ID, build_bot, message_update


async def test_admin_is_unavailable_when_owner_is_not_configured() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(message_update("/admin"))

    assert "MAX_OWNER_CHAT_ID" in client.messages[-1]["text"]


async def test_admin_is_denied_for_other_chats() -> None:
    bot, _, client = build_bot(owner_chat_id=OWNER_CHAT_ID)

    await bot.handle_update(message_update("/admin"))

    assert client.messages[-1]["text"] == "Команда доступна только владельцу."


async def test_admin_help_for_owner() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/admin"))

    assert "Управление визиткой" in client.messages[-1]["text"]
    assert client.messages[-1]["keyboard"] is not None


async def test_set_updates_business_field() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set телефон +7 111 222-33-44"))

    assert db.business_updates == [("phone", "+71112223344")]


async def test_set_rejects_invalid_phone() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set телефон 13"))

    assert db.business_updates == []
    assert "+7 900 000-00-00" in client.messages[-1]["text"]


async def test_set_normalizes_website() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set сайт example.com"))

    assert db.business_updates == [("website", "https://example.com")]


async def test_set_rejects_unsafe_website() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set сайт javascript:alert(1)"))

    assert db.business_updates == []
    assert "example.com" in client.messages[-1]["text"]


async def test_set_rejects_unknown_field() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set цвет красный"))

    assert db.business_updates == []
    assert "Неизвестное поле «цвет»" in client.messages[-1]["text"]
    assert "Поля: название" in client.messages[-1]["text"]


async def test_set_without_argument_shows_format_only() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set"))

    assert db.business_updates == []
    assert client.messages[-1]["text"].startswith("Формат:")
    assert "/price" not in client.messages[-1]["text"]


async def test_set_strips_surrounding_quotes() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update('/set название "Боярушка"'))

    assert db.business_updates == [("name", "Боярушка")]


async def test_set_rejects_empty_name() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set название"))

    assert db.business_updates == []
    assert client.messages[-1]["text"] == "Название не может быть пустым."


async def test_set_rejects_too_long_value() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set описание " + "я" * 501))

    assert db.business_updates == []
    assert "максимум 500 символов" in client.messages[-1]["text"]


async def test_price_add_parses_fields() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/price add Стрижка | 1500 ₽ | Коротко"))

    assert db.services == [
        {"id": 1, "title": "Стрижка", "price": "1500 ₽", "description": "Коротко"}
    ]
    assert "Услуга №1 добавлена." in client.messages[-1]["text"]


async def test_price_add_requires_title() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/price add"))

    assert db.services == []
    assert "Формат: /price add" in client.messages[-1]["text"]


async def test_price_delete() -> None:
    db = FakeDatabase(services=[{"id": 1, "title": "Стрижка", "price": "", "description": ""}])
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/price del 1"))

    assert db.services == []
    assert client.messages[-1]["text"] == "Удалено."
