from typing import Any

from app.bot.admin_menu import handle_callback as handle_admin_callback
from app.bot.context import BotContext
from app.bot.keyboard import back_menu, cancel_menu, client_menu, contacts_menu
from app.bot.lead import PROMPT_NAME
from app.bot.send import answer
from app.bot.states import LEAD_NAME
from app.bot.views import card_text, contacts_text, price_text, route_view, send_card
from app.values import as_dict, as_text


async def handle_callback(ctx: BotContext, update: dict[str, Any], chat_id: int) -> None:
    callback = as_dict(update.get("callback"))
    callback_id = as_text(callback.get("callback_id"))
    payload = as_text(callback.get("payload"))
    if callback_id is None or payload is None:
        return

    if payload == "admin" or payload.startswith("admin:"):
        await handle_admin_callback(ctx, chat_id, callback_id, payload)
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
        await ctx.db.clear_state(chat_id)
        business = await ctx.db.get_business()
        await answer(
            ctx,
            chat_id,
            callback_id,
            card_text(business),
            client_menu(business),
        )
        return

    await send_card(ctx, chat_id)
