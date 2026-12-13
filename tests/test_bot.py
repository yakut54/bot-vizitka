from typing import Any

from app.bot import BotService

CHAT_ID = 10
USER_ID = 20
OWNER_CHAT_ID = 999


class FakeDatabase:
    def __init__(
        self,
        business: dict[str, Any] | None = None,
        services: list[dict[str, Any]] | None = None,
        leads: list[dict[str, Any]] | None = None,
        states: dict[int, dict[str, Any]] | None = None,
    ) -> None:
        self.business = business or {
            "name": "Тестовый бизнес",
            "description": "Описание бизнеса",
            "address": "ул. Ленина, 1",
            "phone": "+7 900 000-00-00",
            "website": "https://example.com",
            "working_hours": "10:00-20:00",
        }
        self.services = list(services or [])
        self.leads = list(leads or [])
        self.states = dict(states or {})
        self.business_updates: list[tuple[str, str]] = []
        self.created_leads: list[dict[str, Any]] = []
        self.closed_leads: list[int] = []

    async def get_business(self) -> dict[str, Any]:
        return dict(self.business)

    async def update_business(self, field: str, value: str) -> None:
        self.business_updates.append((field, value))
        self.business[field] = value

    async def list_services(self) -> list[dict[str, Any]]:
        return [dict(service) for service in self.services]

    async def add_service(self, title: str, price: str, description: str) -> int:
        service_id = len(self.services) + 1
        self.services.append(
            {
                "id": service_id,
                "title": title,
                "price": price,
                "description": description,
            }
        )
        return service_id

    async def delete_service(self, service_id: int) -> bool:
        before = len(self.services)
        self.services = [service for service in self.services if service["id"] != service_id]
        return len(self.services) != before

    async def create_lead(
        self,
        chat_id: int,
        user_id: int | None,
        name: str,
        contact: str,
        question: str,
    ) -> int:
        lead_id = len(self.created_leads) + 1
        self.created_leads.append(
            {
                "id": lead_id,
                "chat_id": chat_id,
                "user_id": user_id,
                "name": name,
                "contact": contact,
                "question": question,
                "status": "new",
            }
        )
        return lead_id

    async def list_leads(self, limit: int = 5) -> list[dict[str, Any]]:
        return [dict(lead) for lead in self.leads[:limit]]

    async def close_lead(self, lead_id: int) -> bool:
        for lead in self.leads:
            if lead["id"] == lead_id and lead["status"] != "done":
                lead["status"] = "done"
                self.closed_leads.append(lead_id)
                return True
        return False

    async def get_state(self, chat_id: int) -> dict[str, Any] | None:
        state = self.states.get(chat_id)
        if state is None:
            return None
        return {"state": state["state"], "payload": dict(state["payload"])}

    async def set_state(
        self,
        chat_id: int,
        state: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.states[chat_id] = {"state": state, "payload": dict(payload or {})}

    async def clear_state(self, chat_id: int) -> None:
        self.states.pop(chat_id, None)


class FakeClient:
    def __init__(self) -> None:
        self.messages: list[dict[str, Any]] = []
        self.answers: list[dict[str, Any]] = []
        self.fail_answers = False

    async def send_message(
        self,
        chat_id: int,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        self.messages.append({"chat_id": chat_id, "text": text, "keyboard": keyboard})

    async def answer_callback(
        self,
        callback_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        if self.fail_answers:
            raise RuntimeError("answers failed")
        self.answers.append({"callback_id": callback_id, "text": text, "keyboard": keyboard})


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
) -> dict[str, Any]:
    return {
        "update_type": "message_callback",
        "timestamp": 2,
        "chat_id": chat_id,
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


async def test_set_updates_business_field() -> None:
    bot, db, _ = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set телефон +7 111 222-33-44"))

    assert db.business_updates == [("phone", "+7 111 222-33-44")]


async def test_set_rejects_unknown_field() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set цвет красный"))

    assert db.business_updates == []
    assert "Неизвестное поле" in client.messages[-1]["text"]


async def test_set_rejects_empty_name() -> None:
    bot, db, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/set название   "))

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


async def test_leads_lists_recent_requests() -> None:
    db = FakeDatabase(
        leads=[
            {
                "id": 3,
                "chat_id": CHAT_ID,
                "name": "Иван",
                "contact": "ivan@example.com",
                "question": "Стрижка",
                "status": "new",
                "created_at": None,
            }
        ]
    )
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/leads"))

    text = client.messages[-1]["text"]
    assert "№3 [new] Иван" in text
    assert "Стрижка" in text


async def test_leads_reports_empty_list() -> None:
    bot, _, client = build_bot(owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/leads"))

    assert client.messages[-1]["text"] == "Заявок пока нет."


async def test_lead_done_closes_request() -> None:
    db = FakeDatabase(
        leads=[
            {
                "id": 3,
                "chat_id": CHAT_ID,
                "name": "Иван",
                "contact": "ivan@example.com",
                "question": "Стрижка",
                "status": "new",
                "created_at": None,
            }
        ]
    )
    bot, _, client = build_bot(database=db, owner_chat_id=CHAT_ID)

    await bot.handle_update(message_update("/lead_done 3"))

    assert db.closed_leads == [3]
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
