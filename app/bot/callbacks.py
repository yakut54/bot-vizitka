from typing import Any

from app.bot.admin_menu import handle_callback as handle_admin_callback
from app.bot.admin_menu import show_menu as show_admin_menu
from app.bot.admin_price import open_menu as open_price_menu
from app.bot.context import BotContext
from app.bot.keyboard import (
    back_menu,
    cancel_menu,
    client_menu,
    contacts_menu,
    stale_menu,
)
from app.bot.lead import PROMPT_NAME
from app.bot.screen import remember_card
from app.bot.send import answer
from app.bot.states import (
    ADMIN_MENU,
    ADMIN_SET,
    ADMIN_STATES,
    LEAD_NAME,
    PRICE_STATES,
)
from app.bot.views import card_text, contacts_text, price_text, route_view
from app.values import as_dict, as_text

CLIENT_PAYLOADS = frozenset({"price", "contacts", "route", "lead"})
STALE_TEXT = (
    "Эта кнопка визитки больше не активна: сейчас открыты настройки. "
    "Вернитесь кнопкой «Открыть настройки»."
)


def callback_mid(update: dict[str, Any]) -> str | None:
    message = as_dict(update.get("message"))
    return as_text(as_dict(message.get("body")).get("mid"))


async def handle_callback(ctx: BotContext, update: dict[str, Any], chat_id: int) -> None:
    callback = as_dict(update.get("callback"))
    callback_id = as_text(callback.get("callback_id"))
    payload = as_text(callback.get("payload"))
    if callback_id is None or payload is None:
        return
    mid = callback_mid(update)
    state = await ctx.db.get_state(chat_id)
    state_name = as_text(state.get("state")) if state else ""

    if payload == "admin" or payload.startswith("admin:"):
        await handle_admin_callback(ctx, chat_id, callback_id, payload, mid)
        return

    if payload in CLIENT_PAYLOADS and state_name in ADMIN_STATES:
        await answer(ctx, chat_id, callback_id, STALE_TEXT, stale_menu(), mid)
        return

    if payload == "price":
        await ctx.db.clear_state(chat_id)
        await answer(ctx, chat_id, callback_id, await price_text(ctx), back_menu())
        return

    if payload == "contacts":
        await ctx.db.clear_state(chat_id)
        business = await ctx.db.get_business()
        await answer(
            ctx,
            chat_id,
            callback_id,
            contacts_text(business),
            contacts_menu(business),
        )
        return

    if payload == "route":
        await ctx.db.clear_state(chat_id)
        text, keyboard = route_view(await ctx.db.get_business())
        await answer(ctx, chat_id, callback_id, text, keyboard)
        return

    if payload == "lead":
        await ctx.db.set_state(chat_id, LEAD_NAME)
        await answer(ctx, chat_id, callback_id, PROMPT_NAME, cancel_menu())
        return

    if payload in {"back", "cancel"}:
        if state_name in {ADMIN_MENU, ADMIN_SET}:
            await show_admin_menu(ctx, chat_id, callback_id, mid)
            return
        if state_name in PRICE_STATES:
            await open_price_menu(ctx, chat_id, callback_id, mid)
            return
        await ctx.db.clear_state(chat_id)
        business = await ctx.db.get_business()
        await answer(
            ctx,
            chat_id,
            callback_id,
            card_text(business),
            client_menu(business),
        )
        await remember_card(ctx, chat_id, mid)
        return

    await ctx.db.clear_state(chat_id)
    business = await ctx.db.get_business()
    await answer(
        ctx,
        chat_id,
        callback_id,
        card_text(business),
        client_menu(business),
    )
    await remember_card(ctx, chat_id, mid)
