from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import back_menu, cancel_menu, price_menu
from app.bot.send import answer, ask, send_text
from app.bot.states import (
    PRICE_DELETE,
    PRICE_DESC,
    PRICE_PRICE,
    PRICE_STATES,
    PRICE_TITLE,
)
from app.bot.views import price_text
from app.values import as_text

PROMPT_TITLE = "Название услуги?"
PROMPT_PRICE = "Цена? Если её нет — отправьте -"
PROMPT_DESC = "Описание? Если не нужно — отправьте -"
MENU_TEXT = "Прайс. Выберите действие."
TITLE_MAX = 100
PRICE_MAX = 50
DESC_MAX = 300


async def open_menu(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None = None,
    note: str | None = None,
) -> None:
    await ctx.db.clear_state(chat_id)
    text = f"{note}\n\n{MENU_TEXT}" if note else MENU_TEXT
    if callback_id is None:
        await send_text(ctx, chat_id, text, price_menu())
        return
    await answer(ctx, chat_id, callback_id, text, price_menu())


async def handle_callback(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    action: str,
) -> None:
    if action == "add":
        await ctx.db.set_state(chat_id, PRICE_TITLE)
        await answer(ctx, chat_id, callback_id, PROMPT_TITLE, cancel_menu())
        return
    if action == "list":
        await answer(
            ctx,
            chat_id,
            callback_id,
            await price_text(ctx),
            back_menu("admin:price"),
        )
        return
    if action == "delete":
        await ctx.db.set_state(chat_id, PRICE_DELETE)
        await answer(
            ctx,
            chat_id,
            callback_id,
            "Пришлите номер услуги для удаления.",
            cancel_menu(),
        )
        return
    await open_menu(ctx, chat_id, callback_id)


async def handle_text(
    ctx: BotContext,
    chat_id: int,
    state_name: str,
    state: dict[str, Any],
    text: str,
) -> None:
    payload = dict(state.get("payload") or {})

    if state_name == PRICE_TITLE:
        if not text or len(text) > TITLE_MAX:
            await ask(ctx, chat_id, f"Название — от 1 до {TITLE_MAX} символов. Ещё раз.")
            return
        payload["title"] = text
        await ctx.db.set_state(chat_id, PRICE_PRICE, payload)
        await ask(ctx, chat_id, PROMPT_PRICE)
        return

    if state_name == PRICE_PRICE:
        price = "" if text == "-" else text
        if len(price) > PRICE_MAX:
            await ask(ctx, chat_id, f"Цена — не длиннее {PRICE_MAX} символов. Ещё раз.")
            return
        payload["price"] = price
        await ctx.db.set_state(chat_id, PRICE_DESC, payload)
        await ask(ctx, chat_id, PROMPT_DESC)
        return

    if state_name == PRICE_DESC:
        description = "" if text == "-" else text
        if len(description) > DESC_MAX:
            await ask(ctx, chat_id, f"Описание — не длиннее {DESC_MAX} символов. Ещё раз.")
            return
        title = as_text(payload.get("title")) or ""
        price = as_text(payload.get("price")) or ""
        service_id = await ctx.db.add_service(title, price, description)
        await open_menu(ctx, chat_id, note=f"Услуга №{service_id} добавлена.")
        return

    if state_name == PRICE_DELETE:
        try:
            service_id = int(text)
        except ValueError:
            await ask(ctx, chat_id, "Нужен номер услуги, например 3.")
            return
        deleted = await ctx.db.delete_service(service_id)
        note = "Удалено." if deleted else "Услуга не найдена."
        await open_menu(ctx, chat_id, note=note)
        return

    if state_name not in PRICE_STATES:
        await open_menu(ctx, chat_id)
