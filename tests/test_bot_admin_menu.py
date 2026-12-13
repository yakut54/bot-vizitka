from tests.fake_client import FakeClient
from tests.fake_database import FakeDatabase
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


async def test_admin_menu_shows_current_values() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin"))

    text = client.answers[0]["text"]
    assert "+7 900 000-00-00" in text
    assert "не заполнено" not in text


async def test_admin_command_edits_existing_screen() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/admin"))
    screen_mid = db.states[CHAT_ID]["payload"]["mid"]
    await bot.handle_update(message_update("/admin"))

    assert len(client.messages) == 1
    assert client.edits[-1]["mid"] == screen_mid
    assert db.states[CHAT_ID]["payload"]["mid"] == screen_mid


async def test_admin_field_button_asks_value_and_saves() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    assert db.states[CHAT_ID]["state"] == "admin_set"
    assert "Телефон" in client.answers[0]["text"]
    assert "+7 900 000-00-00" in client.answers[0]["text"]

    await bot.handle_update(message_update("+7 111 222-33-44"))

    assert db.business_updates == [("phone", "+71112223344")]
    assert db.states[CHAT_ID]["state"] == "admin_menu"
    assert "сохранено" in client.messages[-1]["text"]
    assert "+71112223344" in client.messages[-1]["text"]
    retired = [edit for edit in client.edits if edit["mid"] == "mid.screen"]
    assert retired and retired[-1]["keyboard"] is None


async def test_admin_field_dash_clears_value() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:website"))
    await bot.handle_update(message_update("-"))

    assert db.business_updates == [("website", "")]


async def test_admin_field_rejects_empty_input() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    await bot.handle_update(message_update("   "))

    assert db.business_updates == []
    assert "Отправьте значение текстом" in client.edits[-1]["text"]
    assert db.states[CHAT_ID]["state"] == "admin_set"


async def test_admin_field_rejects_invalid_phone() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    await bot.handle_update(message_update("13"))

    assert db.business_updates == []
    assert "+7 900 000-00-00" in client.edits[-1]["text"]
    assert db.states[CHAT_ID]["state"] == "admin_set"


async def test_admin_field_cancel_returns_to_menu() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    await bot.handle_update(callback_update("cancel"))

    assert db.states[CHAT_ID]["state"] == "admin_menu"
    text = client.answers[-1]["text"]
    assert "Управление визиткой" in text
    payloads = button_payloads(client.answers[-1]["keyboard"])
    assert "admin:field:phone" in payloads
    assert "lead" not in payloads


async def test_admin_field_back_returns_to_menu() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    await bot.handle_update(callback_update("admin:back"))

    assert db.states[CHAT_ID]["state"] == "admin_menu"
    assert "Управление визиткой" in client.answers[-1]["text"]


async def test_admin_text_falls_back_to_new_screen_when_edit_fails() -> None:
    client = FakeClient()
    client.fail_edits = True
    bot, db, _ = build_bot(client=client, owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:field:phone"))
    await bot.handle_update(message_update("+7 111 222-33-44"))

    assert db.states[CHAT_ID]["payload"]["mid"] == "mid.sent.1"


async def test_stale_admin_button_binds_screen_to_its_own_message() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin", mid="mid.old"))

    assert db.states[CHAT_ID]["payload"]["mid"] == "mid.old"


async def test_admin_price_button_starts_add_wizard() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))

    assert db.states[CHAT_ID]["state"] == "admin_price_title"
    assert db.states[CHAT_ID]["payload"]["mid"] == "mid.screen"
    assert "Название услуги" in client.answers[0]["text"]
    assert button_payloads(client.answers[0]["keyboard"]) == ["admin:price:quit"]


async def test_admin_price_wizard_adds_service() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))
    await bot.handle_update(message_update("Стрижка"))
    await bot.handle_update(message_update("1500"))
    await bot.handle_update(message_update("Коротко"))

    assert db.services == [{"id": 1, "title": "Стрижка", "price": "1500", "description": "Коротко"}]
    assert "Услуга №1 добавлена." in client.messages[-1]["text"]
    assert "admin:price:add" in button_payloads(client.messages[-1]["keyboard"])


async def test_admin_price_wizard_validation_edits_same_screen() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))
    await bot.handle_update(message_update("-"))
    await bot.handle_update(message_update("Стрижка"))
    await bot.handle_update(message_update("1500"))

    assert db.states[CHAT_ID]["state"] == "admin_price_desc"
    assert client.edits[-1]["mid"] == "mid.screen"
    assert "Шаг 3 из 3" in client.edits[-1]["text"]


async def test_admin_price_back_returns_to_price_menu() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:add"))
    await bot.handle_update(callback_update("admin:price:quit"))

    assert db.states[CHAT_ID]["state"] == "admin_menu"
    assert db.states[CHAT_ID]["payload"]["screen"] == "price"
    assert "Прайс" in client.answers[-1]["text"]


async def test_admin_price_list_shows_delete_buttons_and_confirms() -> None:
    db = FakeDatabase(
        services=[
            {"id": 1, "title": "Стрижка", "price": "1500", "description": ""},
            {"id": 2, "title": "Борода", "price": "700", "description": ""},
        ]
    )
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:list"))
    assert "№1 Стрижка — 1500" in client.answers[-1]["text"]
    assert "admin:price:del:1" in button_payloads(client.answers[-1]["keyboard"])

    await bot.handle_update(callback_update("admin:price:del:1"))
    assert "Удалить услугу «Стрижка»?" in client.answers[-1]["text"]

    await bot.handle_update(callback_update("admin:price:delok:1"))
    assert [service["id"] for service in db.services] == [2]
    assert "Удалено." in client.answers[-1]["text"]


async def test_admin_price_delete_cancelled_keeps_service() -> None:
    db = FakeDatabase(services=[{"id": 1, "title": "Стрижка", "price": "", "description": ""}])
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin:price:del:1"))
    await bot.handle_update(callback_update("admin:price:list"))

    assert [service["id"] for service in db.services] == [1]
    assert "Стрижка" in client.answers[-1]["text"]


async def test_admin_exit_returns_to_client_card() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await db.set_state(CHAT_ID, "admin_set", {"field": "phone"})

    await bot.handle_update(callback_update("admin:exit"))

    assert db.states[CHAT_ID]["state"] == "owner_card"
    assert db.states[CHAT_ID]["payload"]["mid"] == "mid.screen"
    assert "Тестовый бизнес" in client.answers[0]["text"]
    assert "price" in button_payloads(client.answers[0]["keyboard"])


async def test_admin_entry_detaches_client_card() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/start"))
    card_mid = db.states[CHAT_ID]["payload"]["mid"]

    await bot.handle_update(message_update("/admin"))

    detached = [edit for edit in client.edits if edit["mid"] == card_mid]
    assert detached and detached[-1]["keyboard"] is None
    assert "Тестовый бизнес" in detached[-1]["text"]
    assert db.states[CHAT_ID]["state"] == "admin_menu"


async def test_stale_client_button_points_back_to_admin() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/admin"))

    await bot.handle_update(callback_update("contacts"))

    assert "не активна" in client.answers[-1]["text"]
    assert button_payloads(client.answers[-1]["keyboard"]) == ["admin"]


async def test_unknown_owner_command_suggests_admin() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)
    await bot.handle_update(message_update("/admin"))

    await bot.handle_update(message_update("/fdmin"))

    text = client.messages[-1]["text"]
    assert "Неизвестная команда: /fdmin" in text
    assert "/admin?" in text
    assert "Управление визиткой" not in text
    assert db.states[CHAT_ID]["state"] == "admin_menu"


async def test_unknown_owner_command_without_close_match() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/zzz"))

    assert "Возможно" not in client.messages[-1]["text"]


async def test_admin_menu_text_answers_with_hint() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin"))
    await bot.handle_update(message_update("привет"))

    assert db.states[CHAT_ID]["state"] == "admin_menu"
    assert db.states[CHAT_ID]["payload"]["mid"] != "mid.screen"
    assert client.edits[-1]["mid"] == "mid.screen"
    assert client.edits[-1]["keyboard"] is None
    assert "/set" in client.messages[-1]["text"]
    assert "/price" in client.messages[-1]["text"]
    assert "admin:field:phone" in button_payloads(client.messages[-1]["keyboard"])


async def test_commands_still_work_while_admin_menu_is_open() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(callback_update("admin"))
    await bot.handle_update(message_update("/id"))

    assert f"chat_id: {CHAT_ID}" in client.messages[-1]["text"]
    assert db.states[CHAT_ID]["state"] == "admin_menu"
