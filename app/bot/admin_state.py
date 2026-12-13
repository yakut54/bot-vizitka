from typing import Any

from app.bot.admin_field import handle_set_value
from app.bot.admin_price_wizard import handle_text as handle_price_text
from app.bot.context import BotContext
from app.bot.states import ADMIN_SET


async def handle_state(
    ctx: BotContext,
    chat_id: int,
    state_name: str,
    state: dict[str, Any],
    text: str,
) -> None:
    if not ctx.is_owner(chat_id):
        await ctx.db.clear_state(chat_id)
        return
    if state_name == ADMIN_SET:
        await handle_set_value(ctx, chat_id, state, text)
        return
    await handle_price_text(ctx, chat_id, state_name, state, text)
