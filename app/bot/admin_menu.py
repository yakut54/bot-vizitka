from app.bot.admin_field import handle_set_value, prompt_field
from app.bot.admin_leads import close as close_lead
from app.bot.admin_leads import show as show_leads
from app.bot.admin_price import handle_callback as price_callback
from app.bot.admin_price import open_menu as open_price_menu
from app.bot.admin_root import show_menu
from app.bot.context import BotContext
from app.bot.keyboard import client_menu
from app.bot.screen import remember_card
from app.bot.send import answer
from app.bot.views import card_text

DENIED = "Команда доступна только владельцу."


async def handle_callback(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    payload: str,
    mid: str | None = None,
) -> None:
    if not ctx.is_owner(chat_id):
        await answer(ctx, chat_id, callback_id, DENIED)
        return

    if payload.startswith("admin:field:"):
        field = payload.removeprefix("admin:field:")
        await prompt_field(ctx, chat_id, callback_id, field, mid)
        return
    if payload == "admin:price":
        await open_price_menu(ctx, chat_id, callback_id, mid)
        return
    if payload == "admin:price:back":
        await show_menu(ctx, chat_id, callback_id, mid)
        return
    if payload.startswith("admin:price:"):
        action = payload.removeprefix("admin:price:")
        await price_callback(ctx, chat_id, callback_id, action, mid)
        return
    if payload == "admin:leads":
        await show_leads(ctx, chat_id, callback_id)
        return
    if payload.startswith("admin:lead:done:"):
        lead_id = payload.removeprefix("admin:lead:done:")
        await close_lead(ctx, chat_id, callback_id, lead_id)
        return
    if payload == "admin:exit":
        await exit_menu(ctx, chat_id, callback_id, mid)
        return
    await show_menu(ctx, chat_id, callback_id, mid)


async def exit_menu(ctx: BotContext, chat_id: int, callback_id: str, mid: str | None) -> None:
    await ctx.db.clear_state(chat_id)
    business = await ctx.db.get_business()
    await answer(ctx, chat_id, callback_id, card_text(business), client_menu(business))
    await remember_card(ctx, chat_id, mid)


__all__ = ["handle_callback", "handle_set_value", "show_menu"]
