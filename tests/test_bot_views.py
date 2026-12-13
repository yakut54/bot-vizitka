from tests.fake_client import FakeClient
from tests.fake_database import FakeDatabase
from tests.helpers import CHAT_ID, USER_ID, build_bot, button_payloads, callback_update


async def test_price_callback_answers_with_services() -> None:
    db = FakeDatabase(
        services=[
            {"id": 1, "title": "Стрижка", "price": "1500 ₽", "description": ""},
        ]
    )
    bot, _, client = build_bot(database=db)

    await bot.handle_update(callback_update("price"))

    assert client.answers[0]["callback_id"] == "cb-1"
    assert "Стрижка — 1500 ₽" in client.answers[0]["text"]
    assert button_payloads(client.answers[0]["keyboard"]) == ["back"]


async def test_price_callback_without_services_reports_empty_price_list() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(callback_update("price"))

    assert client.answers[0]["text"] == "Прайс пока не заполнен."


async def test_contacts_callback_shows_contacts() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(callback_update("contacts"))

    text = client.answers[0]["text"]
    assert "Телефон: +7 900 000-00-00" in text
    assert "Адрес: ул. Ленина, 1" in text
    assert "Часы работы: 10:00-20:00" in text


async def test_route_callback_builds_maps_link() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(callback_update("route"))

    text = client.answers[0]["text"]
    assert "ул. Ленина, 1" in text
    buttons = client.answers[0]["keyboard"]["payload"]["buttons"]
    assert buttons[0][0]["url"].startswith("https://yandex.ru/maps/?text=")


async def test_route_callback_without_address() -> None:
    db = FakeDatabase(business={"name": "Бизнес"})
    bot, _, client = build_bot(database=db)

    await bot.handle_update(callback_update("route"))

    assert client.answers[0]["text"] == "Адрес пока не указан."


async def test_answer_error_falls_back_to_message() -> None:
    client = FakeClient()
    client.fail_answers = True
    bot, _, _ = build_bot(client=client)

    await bot.handle_update(callback_update("price"))

    assert client.answers == []
    assert "Прайс пока не заполнен." in client.messages[-1]["text"]


async def test_callback_without_top_level_chat_id_uses_message_recipient() -> None:
    bot, _, client = build_bot()

    await bot.handle_update(
        {
            "update_type": "message_callback",
            "timestamp": 1797133216735,
            "user_locale": "ru",
            "message": {
                "sender": {"is_bot": True, "user_id": 1},
                "recipient": {"chat_id": CHAT_ID, "user_id": USER_ID, "chat_type": "dialog"},
                "body": {"mid": "mid.1", "text": "Моя визитка"},
            },
            "callback": {
                "callback_id": "cb-real",
                "payload": "price",
                "timestamp": 1797133216735,
                "user": {"user_id": USER_ID, "is_bot": False},
            },
        }
    )

    assert len(client.answers) == 1
    assert client.answers[0]["callback_id"] == "cb-real"


async def test_update_without_any_chat_id_is_skipped() -> None:
    bot, _, client = build_bot()

    await bot.handle_update({"update_type": "message_callback", "timestamp": 1})

    assert client.answers == []
    assert client.messages == []
