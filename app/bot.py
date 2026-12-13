import logging
from typing import Any
from urllib.parse import quote

from app.db import Database
from app.max_client import MaxClient
from app.values import as_dict, as_int, as_text

logger = logging.getLogger(__name__)

STATE_LEAD_NAME = "lead_name"
STATE_LEAD_CONTACT = "lead_contact"
STATE_LEAD_QUESTION = "lead_question"
LEAD_STATES = frozenset({STATE_LEAD_NAME, STATE_LEAD_CONTACT, STATE_LEAD_QUESTION})

MAX_TEXT_LENGTH = 3900
NAME_MAX_LENGTH = 100
CONTACT_MAX_LENGTH = 100
QUESTION_MAX_LENGTH = 2000
FIELD_VALUE_MAX_LENGTH = 500

FIELD_ALIASES = {
    "название": "name",
    "имя": "name",
    "name": "name",
    "описание": "description",
    "description": "description",
    "адрес": "address",
    "address": "address",
    "телефон": "phone",
    "phone": "phone",
    "сайт": "website",
    "website": "website",
    "часы": "working_hours",
    "hours": "working_hours",
}

ADMIN_HELP = (
    "Управление визиткой:\n\n"
    "/set название <текст>\n"
    "/set описание <текст>\n"
    "/set адрес <текст>\n"
    "/set телефон <текст>\n"
    "/set сайт <url>\n"
    "/set часы <текст>\n\n"
    "/price list\n"
    "/price add Название | Цена | Описание\n"
    "/price del <id>\n\n"
    "/leads — последние заявки\n"
    "/lead_done <id> — закрыть заявку"
)


def _keyboard(rows: list[list[dict[str, Any]]]) -> dict[str, Any]:
    return {"type": "inline_keyboard", "payload": {"buttons": rows}}


def _callback_button(text: str, payload: str) -> dict[str, Any]:
    return {"type": "callback", "text": text, "payload": payload}


def _link_button(text: str, url: str) -> dict[str, Any]:
    return {"type": "link", "text": text, "url": url}


def _resolve_chat_id(update: dict[str, Any]) -> int | None:
    direct = as_int(update.get("chat_id"))
    if direct is not None:
        return direct
    containers = (update, as_dict(update.get("callback")))
    for container in containers:
        message = as_dict(container.get("message"))
        chat_id = as_int(as_dict(message.get("recipient")).get("chat_id"))
        if chat_id is not None:
            return chat_id
    return None


class BotService:
    def __init__(
        self,
        database: Database,
        client: MaxClient,
        owner_chat_id: int = 0,
    ) -> None:
        self._db = database
        self._client = client
        self._owner_chat_id = owner_chat_id

    async def handle_update(self, update: dict[str, Any]) -> None:
        update_type = as_text(update.get("update_type"))
        chat_id = _resolve_chat_id(update)
        if update_type is None or chat_id is None:
            logger.warning(
                "Skipping update without chat_id: update_type=%s",
                update_type,
            )
            return

        if update_type == "bot_started":
            await self._db.clear_state(chat_id)
            await self._send_card(chat_id)
            return

        if update_type == "message_callback":
            await self._handle_callback(update, chat_id)
            return

        if update_type == "message_created":
            await self._handle_message(update, chat_id)

    async def _handle_callback(self, update: dict[str, Any], chat_id: int) -> None:
        callback = as_dict(update.get("callback"))
        callback_id = as_text(callback.get("callback_id"))
        payload = as_text(callback.get("payload"))
        if callback_id is None or payload is None:
            return

        if payload == "price":
            await self._db.clear_state(chat_id)
            text = await self._price_text()
            keyboard = _keyboard([[_callback_button("Назад", "back")]])
            await self._answer(chat_id, callback_id, text, keyboard)
            return

        if payload == "contacts":
            await self._db.clear_state(chat_id)
            business = await self._db.get_business()
            keyboard = self._contacts_keyboard(business)
            await self._answer(chat_id, callback_id, self._contacts_text(business), keyboard)
            return

        if payload == "route":
            await self._db.clear_state(chat_id)
            business = await self._db.get_business()
            text, keyboard = self._route_view(business)
            await self._answer(chat_id, callback_id, text, keyboard)
            return

        if payload == "lead":
            await self._db.set_state(chat_id, STATE_LEAD_NAME)
            keyboard = _keyboard([[_callback_button("Отмена", "cancel")]])
            await self._answer(
                chat_id,
                callback_id,
                "Как к вам обращаться? Напишите имя.",
                keyboard,
            )
            return

        if payload in {"back", "cancel"}:
            await self._db.clear_state(chat_id)
            business = await self._db.get_business()
            await self._answer(
                chat_id,
                callback_id,
                self._card_text(business),
                self._main_keyboard(business),
            )
            return

        await self._send_card(chat_id)

    async def _handle_message(self, update: dict[str, Any], chat_id: int) -> None:
        message = as_dict(update.get("message"))
        sender = as_dict(message.get("sender"))
        if sender.get("is_bot") is True:
            return

        body = as_dict(message.get("body"))
        text = (as_text(body.get("text")) or "").strip()
        user_id = as_int(sender.get("user_id"))
        normalized = text.lower()

        if normalized in {"/start", "/help", "начать"}:
            await self._db.clear_state(chat_id)
            await self._send_card(chat_id)
            return

        if normalized in {"/cancel", "отмена"}:
            await self._db.clear_state(chat_id)
            await self._send_text(chat_id, "Действие отменено.")
            await self._send_card(chat_id)
            return

        if normalized == "/id":
            user_part = str(user_id) if user_id is not None else "нет"
            await self._send_text(
                chat_id,
                f"chat_id: {chat_id}\nuser_id: {user_part}",
            )
            return

        state = await self._db.get_state(chat_id)
        if state is not None and as_text(state.get("state")) in LEAD_STATES:
            await self._handle_lead_step(chat_id, user_id, state, text)
            return

        if text.startswith("/"):
            await self._handle_command(chat_id, text)
            return

        business = await self._db.get_business()
        await self._send_text(
            chat_id,
            "Выберите действие на клавиатуре или напишите /start.",
            self._main_keyboard(business),
        )

    async def _handle_lead_step(
        self,
        chat_id: int,
        user_id: int | None,
        state: dict[str, Any],
        text: str,
    ) -> None:
        state_name = as_text(state.get("state")) or ""
        payload = as_dict(state.get("payload"))

        if not text:
            await self._ask(chat_id, "Пожалуйста, отправьте ответ текстом.")
            return

        if state_name == STATE_LEAD_NAME:
            if len(text) > NAME_MAX_LENGTH:
                await self._ask(
                    chat_id,
                    f"Имя должно быть не длиннее {NAME_MAX_LENGTH} символов. Напишите ещё раз.",
                )
                return
            payload["name"] = text
            await self._db.set_state(chat_id, STATE_LEAD_CONTACT, payload)
            await self._ask(chat_id, "Как с вами связаться? Телефон, @username или email.")
            return

        if state_name == STATE_LEAD_CONTACT:
            if len(text) > CONTACT_MAX_LENGTH:
                await self._ask(
                    chat_id,
                    f"Контакт должен быть не длиннее {CONTACT_MAX_LENGTH} символов. "
                    "Напишите ещё раз.",
                )
                return
            payload["contact"] = text
            await self._db.set_state(chat_id, STATE_LEAD_QUESTION, payload)
            await self._ask(chat_id, "Опишите ваш вопрос или задачу.")
            return

        if state_name == STATE_LEAD_QUESTION:
            if len(text) > QUESTION_MAX_LENGTH:
                await self._ask(
                    chat_id,
                    f"Вопрос должен быть не длиннее {QUESTION_MAX_LENGTH} символов. "
                    "Напишите ещё раз.",
                )
                return
            name = as_text(payload.get("name")) or ""
            contact = as_text(payload.get("contact")) or ""
            lead_id = await self._db.create_lead(chat_id, user_id, name, contact, text)
            await self._db.clear_state(chat_id)
            business = await self._db.get_business()
            await self._send_text(
                chat_id,
                f"Спасибо! Заявка №{lead_id} принята. Свяжемся с вами в ближайшее время.",
                self._main_keyboard(business),
            )
            await self._notify_owner(lead_id, name, contact, text)

    async def _handle_command(self, chat_id: int, text: str) -> None:
        command, _, argument = text.partition(" ")
        command = command.lower()
        argument = argument.strip()

        if command == "/admin":
            if self._owner_chat_id <= 0:
                await self._send_text(
                    chat_id,
                    "Владелец ещё не настроен. Отправьте /id и укажите chat_id "
                    "в MAX_OWNER_CHAT_ID.",
                )
                return
            if not self._is_owner(chat_id):
                await self._send_text(chat_id, "Команда доступна только владельцу.")
                return
            await self._send_text(chat_id, ADMIN_HELP)
            return

        if not self._is_owner(chat_id):
            await self._send_text(chat_id, "Неизвестная команда. Напишите /start.")
            return

        if command == "/set":
            await self._handle_set(chat_id, argument)
            return

        if command == "/price":
            await self._handle_price(chat_id, argument)
            return

        if command == "/leads":
            await self._show_leads(chat_id)
            return

        if command == "/lead_done":
            await self._close_lead(chat_id, argument)
            return

        await self._send_text(chat_id, ADMIN_HELP)

    async def _handle_set(self, chat_id: int, argument: str) -> None:
        field, _, value = argument.partition(" ")
        key = FIELD_ALIASES.get(field.lower())
        if key is None:
            await self._send_text(chat_id, "Неизвестное поле.\n\n" + ADMIN_HELP)
            return

        value = value.strip()
        if key == "name" and not value:
            await self._send_text(chat_id, "Название не может быть пустым.")
            return
        if len(value) > FIELD_VALUE_MAX_LENGTH:
            await self._send_text(
                chat_id,
                f"Слишком длинное значение, максимум {FIELD_VALUE_MAX_LENGTH} символов.",
            )
            return

        await self._db.update_business(key, value)
        await self._send_text(chat_id, "Сохранено.")
        await self._send_card(chat_id)

    async def _handle_price(self, chat_id: int, argument: str) -> None:
        subcommand, _, rest = argument.partition(" ")
        subcommand = subcommand.lower()
        rest = rest.strip()

        if not argument or subcommand == "list":
            await self._send_text(chat_id, await self._price_text())
            return

        if subcommand == "add":
            parts = [part.strip() for part in rest.split("|")]
            title = parts[0] if parts else ""
            price = parts[1] if len(parts) > 1 else ""
            description = parts[2] if len(parts) > 2 else ""
            if not title:
                await self._send_text(
                    chat_id,
                    "Формат: /price add Название | Цена | Описание",
                )
                return
            if len(title) > 100 or len(price) > 50 or len(description) > 300:
                await self._send_text(chat_id, "Слишком длинное значение.")
                return
            service_id = await self._db.add_service(title, price, description)
            await self._send_text(chat_id, f"Услуга №{service_id} добавлена.")
            return

        if subcommand == "del":
            try:
                service_id = int(rest)
            except ValueError:
                await self._send_text(chat_id, "Формат: /price del <id>")
                return
            deleted = await self._db.delete_service(service_id)
            await self._send_text(chat_id, "Удалено." if deleted else "Услуга не найдена.")
            return

        await self._send_text(
            chat_id,
            "Формат: /price list, /price add Название | Цена | Описание, /price del <id>",
        )

    async def _show_leads(self, chat_id: int) -> None:
        leads = await self._db.list_leads()
        if not leads:
            await self._send_text(chat_id, "Заявок пока нет.")
            return

        lines = ["Последние заявки:"]
        for lead in leads:
            lines.append(
                f"№{lead['id']} [{lead['status']}] {lead['name']}, "
                f"{lead['contact']}: {lead['question']}",
            )
        await self._send_text(chat_id, "\n".join(lines))

    async def _close_lead(self, chat_id: int, argument: str) -> None:
        try:
            lead_id = int(argument)
        except ValueError:
            await self._send_text(chat_id, "Формат: /lead_done <id>")
            return
        closed = await self._db.close_lead(lead_id)
        await self._send_text(
            chat_id,
            "Заявка закрыта." if closed else "Заявка не найдена или уже закрыта.",
        )

    async def _send_card(self, chat_id: int) -> None:
        business = await self._db.get_business()
        await self._send_text(
            chat_id,
            self._card_text(business),
            self._main_keyboard(business),
        )

    async def _send_text(
        self,
        chat_id: int,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        try:
            await self._client.send_message(chat_id, text[:MAX_TEXT_LENGTH], keyboard)
        except Exception:
            logger.exception("Failed to send message to chat %s", chat_id)

    async def _answer(
        self,
        chat_id: int,
        callback_id: str,
        text: str,
        keyboard: dict[str, Any] | None = None,
    ) -> None:
        try:
            await self._client.answer_callback(
                callback_id,
                text[:MAX_TEXT_LENGTH],
                keyboard,
            )
        except Exception:
            logger.exception("Failed to answer callback %s", callback_id)
            await self._send_text(chat_id, text, keyboard)

    async def _ask(self, chat_id: int, text: str) -> None:
        keyboard = _keyboard([[_callback_button("Отмена", "cancel")]])
        await self._send_text(chat_id, text, keyboard)

    async def _notify_owner(
        self,
        lead_id: int,
        name: str,
        contact: str,
        question: str,
    ) -> None:
        if self._owner_chat_id <= 0:
            return
        text = f"Новая заявка №{lead_id}\n\nИмя: {name}\nКонтакт: {contact}\nВопрос: {question}"
        await self._send_text(self._owner_chat_id, text)

    async def _price_text(self) -> str:
        services = await self._db.list_services()
        if not services:
            return "Прайс пока не заполнен."
        lines = ["Прайс:"]
        for service in services:
            title = as_text(service.get("title")) or ""
            price = as_text(service.get("price")) or ""
            description = as_text(service.get("description")) or ""
            line = f"• {title}"
            if price:
                line += f" — {price}"
            if description:
                line += f"\n  {description}"
            lines.append(line)
        return "\n".join(lines)

    def _card_text(self, business: dict[str, Any]) -> str:
        name = as_text(business.get("name")) or "Визитка"
        description = as_text(business.get("description")) or ""
        return f"{name}\n\n{description}".strip()

    def _main_keyboard(self, business: dict[str, Any]) -> dict[str, Any]:
        rows = [
            [
                _callback_button("Прайс", "price"),
                _callback_button("Контакты", "contacts"),
            ],
            [
                _callback_button("Как добраться", "route"),
                _callback_button("Оставить заявку", "lead"),
            ],
        ]
        website = as_text(business.get("website")) or ""
        if website:
            rows.append([_link_button("Открыть сайт", website)])
        return _keyboard(rows)

    def _contacts_text(self, business: dict[str, Any]) -> str:
        lines = []
        phone = as_text(business.get("phone")) or ""
        address = as_text(business.get("address")) or ""
        working_hours = as_text(business.get("working_hours")) or ""
        if phone:
            lines.append(f"Телефон: {phone}")
        if address:
            lines.append(f"Адрес: {address}")
        if working_hours:
            lines.append(f"Часы работы: {working_hours}")
        if not lines:
            return "Контакты пока не заполнены."
        return "Контакты:\n\n" + "\n".join(lines)

    def _contacts_keyboard(self, business: dict[str, Any]) -> dict[str, Any]:
        rows = []
        website = as_text(business.get("website")) or ""
        if website:
            rows.append([_link_button("Открыть сайт", website)])
        rows.append([_callback_button("Назад", "back")])
        return _keyboard(rows)

    def _route_view(self, business: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        address = as_text(business.get("address")) or ""
        back_row = [_callback_button("Назад", "back")]
        if not address:
            return "Адрес пока не указан.", _keyboard([back_row])
        maps_url = f"https://yandex.ru/maps/?text={quote(address)}"
        keyboard = _keyboard([[_link_button("Открыть на карте", maps_url)], back_row])
        return f"Как добраться:\n\n{address}", keyboard

    def _is_owner(self, chat_id: int) -> bool:
        return self._owner_chat_id > 0 and chat_id == self._owner_chat_id
