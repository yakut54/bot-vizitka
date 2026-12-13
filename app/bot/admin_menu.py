from typing import Any

from app.bot.admin_leads import close as close_lead
from app.bot.admin_leads import show as show_leads
from app.bot.admin_price import handle_callback as price_callback
from app.bot.admin_price import open_menu as open_price_menu
from app.bot.context import BotContext
from app.bot.keyboard import admin_menu, cancel_menu, client_menu
from app.bot.send import answer, ask, send_text
from app.bot.states import ADMIN_HELP, ADMIN_SET, FIELD_LABELS, FIELD_MAX
from app.bot.views import card_text
from app.values import as_dict, as_text

PROMPT_VALUE = "Введите новое значение: {label}. Чтобы очистить — отправьте -."
DENIED = "Команда доступна только владельцу."


async def show_menu(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None = None,
    note: str | None = None,
) -> None:
    await ctx.db.clear_state(chat_id)
    text = f"{note}\n\n{ADMIN_HELP}" if note else ADMIN_HELP
    if callback_id is None:
        await send_text(ctx, chat_id, text, admin_menu())
        return
    await answer(ctx, chat_id, callback_id, text, admin_menu())


async def handle_callback(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    payload: str,
) -> None:
    if not ctx.is_owner(chat_id):
        await answer(ctx, chat_id, callback_id, DENIED)
        return

    if payload.startswith("admin:field:"):
        await prompt_field(ctx, chat_id, callback_id, payload.removeprefix("admin:field:"))
        return
    if payload == "admin:price":
        await open_price_menu(ctx, chat_id, callback_id)
        return
    if payload == "admin:price:back":
        await show_menu(ctx, chat_id, callback_id)
        return
    if payload.startswith("admin:price:"):
        action = payload.removeprefix("admin:price:")
        await price_callback(ctx, chat_id, callback_id, action)
        return
    if payload == "admin:leads":
        await show_leads(ctx, chat_id, callback_id)
        return
    if payload.startswith("admin:lead:done:"):
        lead_id = payload.removeprefix("admin:lead:done:")
        await close_lead(ctx, chat_id, callback_id, lead_id)
        return
    if payload == "admin:exit":
        await exit_menu(ctx, chat_id, callback_id)
        return
    await show_menu(ctx, chat_id, callback_id)


async def prompt_field(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    field: str,
) -> None:
    label = FIELD_LABELS.get(field)
    if label is None:
        await show_menu(ctx, chat_id, callback_id)
        return
    await ctx.db.set_state(chat_id, ADMIN_SET, {"field": field})
    await answer(ctx, chat_id, callback_id, PROMPT_VALUE.format(label=label), cancel_menu())


async def handle_set_value(
    ctx: BotContext,
    chat_id: int,
    state: dict[str, Any],
    text: str,
) -> None:
    field = as_text(as_dict(state.get("payload")).get("field")) or ""
    if field not in FIELD_LABELS:
        await show_menu(ctx, chat_id)
        return

    value = "" if text == "-" else text
    if field == "name" and not value:
        await ask(ctx, chat_id, "Название не может быть пустым.")
        return
    if len(value) > FIELD_MAX:
        await ask(ctx, chat_id, f"Слишком длинное значение, максимум {FIELD_MAX} символов.")
        return

    await ctx.db.update_business(field, value)
    await show_menu(ctx, chat_id, note="Сохранено.")


async def exit_menu(ctx: BotContext, chat_id: int, callback_id: str) -> None:
    await ctx.db.clear_state(chat_id)
    business = await ctx.db.get_business()
    await answer(ctx, chat_id, callback_id, card_text(business), client_menu(business))
