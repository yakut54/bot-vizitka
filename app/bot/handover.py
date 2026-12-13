import logging
from typing import Any

from app.bot.context import BotContext
from app.bot.screen import mid_of
from app.bot.send import send_text
from app.bot.states import ADMIN_MENU, ROOT_SCREEN
from app.values import as_dict, as_text

logger = logging.getLogger(__name__)


async def retire(ctx: BotContext, chat_id: int, old_mid: str | None) -> None:
    """Если бот перешёл на новое сообщение — гасит пульт предыдущего экрана."""
    if not old_mid:
        return
    state = await ctx.db.get_state(chat_id)
    new_mid = mid_of(state)
    if new_mid and new_mid != old_mid:
        try:
            await ctx.client.detach_keyboard(old_mid)
        except Exception:
            logger.exception("Failed to retire keyboard of message %s", old_mid)


async def handover(
    ctx: BotContext,
    chat_id: int,
    text: str,
    keyboard: dict[str, Any],
    screen: str = ROOT_SCREEN,
) -> None:
    """Новый ответ несёт пульт; у предыдущего экрана кнопки снимаются."""
    state = await ctx.db.get_state(chat_id)
    old_mid = mid_of(state) if state is not None else None
    new_mid = await send_text(ctx, chat_id, text, keyboard)
    if old_mid and old_mid != new_mid:
        try:
            await ctx.client.detach_keyboard(old_mid)
        except Exception:
            logger.exception("Failed to retire keyboard of message %s", old_mid)
    await ctx.db.set_state(chat_id, ADMIN_MENU, {"mid": new_mid, "screen": screen})


def state_screen(state: dict[str, Any] | None) -> str:
    if state is None:
        return ROOT_SCREEN
    payload = as_dict(state.get("payload"))
    return as_text(payload.get("screen")) or ROOT_SCREEN
