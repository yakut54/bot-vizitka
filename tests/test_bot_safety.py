import asyncio

from app.values import clip, normalize_phone, safe_url
from tests.fake_database import FakeDatabase
from tests.helpers import CHAT_ID, build_bot, callback_update, message_update


async def test_card_has_no_website_link_for_invalid_url() -> None:
    db = FakeDatabase(business={"name": "Бизнес", "website": "javascript:alert(1)"})
    bot, _, client = build_bot(database=db)

    await bot.handle_update(message_update("/start"))

    rows = client.messages[-1]["keyboard"]["payload"]["buttons"]
    links = [button for row in rows for button in row if button.get("type") == "link"]
    assert links == []


async def test_card_has_website_link_for_valid_url() -> None:
    db = FakeDatabase(business={"name": "Бизнес", "website": "example.com"})
    bot, _, client = build_bot(database=db)

    await bot.handle_update(message_update("/start"))

    rows = client.messages[-1]["keyboard"]["payload"]["buttons"]
    links = [button for row in rows for button in row if button.get("type") == "link"]
    assert links and links[0]["url"] == "https://example.com"


async def test_leads_text_is_trimmed_to_max_length() -> None:
    from app.bot.admin_leads import leads_text
    from app.values import MAX_TEXT

    leads = [
        {
            "id": index,
            "status": "new",
            "name": "И",
            "contact": "и",
            "question": "я" * 2000,
        }
        for index in range(5)
    ]
    text = leads_text(leads)

    assert len(text) <= MAX_TEXT
    assert "показаны не все" in text


async def test_unknown_callback_payload_falls_back_to_card() -> None:
    bot, db, client = build_bot()
    await db.set_state(CHAT_ID, "lead_name")

    await bot.handle_update(callback_update("mystery"))

    assert "Описание бизнеса" in client.answers[-1]["text"]


async def test_service_list_without_titles_does_not_crash() -> None:
    db = FakeDatabase(services=[{"id": 1}])
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/admin"))
    await bot.handle_update(callback_update("admin:price:list"))

    assert "Прайс" in client.answers[-1]["text"]


async def test_updates_are_serialized_per_chat() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await asyncio.gather(
        bot.handle_update(message_update("/admin")),
        bot.handle_update(message_update("/admin")),
    )

    assert db.states[CHAT_ID]["state"] == "admin_menu"


async def test_set_success_always_answers_at_the_bottom() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/admin"))
    before = len(client.messages)

    await bot.handle_update(message_update("/set name 15"))

    assert db.business_updates == [("name", "15")]
    assert len(client.messages) == before + 1
    assert "сохранено" in client.messages[-1]["text"].lower()
    assert "15" in client.messages[-1]["text"]


async def test_field_input_success_answers_at_the_bottom() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/admin"))
    await bot.handle_update(callback_update("admin:field:name"))
    before = len(client.messages)

    await bot.handle_update(message_update("Боярушка"))

    assert db.business_updates == [("name", "Боярушка")]
    assert len(client.messages) == before + 1
    assert "сохранено" in client.messages[-1]["text"].lower()


async def test_price_wizard_success_answers_at_the_bottom() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/admin"))
    await bot.handle_update(callback_update("admin:price:add"))
    await bot.handle_update(message_update("Стрижка"))
    await bot.handle_update(message_update("1500"))
    before = len(client.messages)

    await bot.handle_update(message_update("Коротко"))

    assert db.services == [{"id": 1, "title": "Стрижка", "price": "1500", "description": "Коротко"}]
    assert len(client.messages) == before + 1
    assert "добавлена" in client.messages[-1]["text"].lower()


def test_phone_normalization_cases() -> None:
    assert normalize_phone("+7 900 123-45-67") == "+79001234567"
    assert normalize_phone("8(900)1234567") == "+79001234567"
    assert normalize_phone("9001234567") == "+79001234567"
    assert normalize_phone("13") is None
    assert normalize_phone("+1 900 123 45 67") is None


def test_safe_url_rejects_dangerous_schemes() -> None:
    assert safe_url("javascript:alert(1)") is None
    assert safe_url("data:text/html,<b>x</b>") is None
    assert safe_url("file:///etc/passwd") is None
    assert safe_url("https://exa mple.com") is None
    assert safe_url("example.com") == "https://example.com"
    assert safe_url("http://example.com/a?b=1") == "http://example.com/a?b=1"


def test_clip_shortens_text() -> None:
    assert clip("кот", 10) == "кот"
    assert clip("к" * 20, 10).endswith("…")
    assert len(clip("к" * 20, 10)) == 10


async def test_button_texts_are_clipped() -> None:
    from app.bot.keyboard import callback

    button = callback("я" * 200, "admin:price:add")
    assert len(button["text"]) <= 60
