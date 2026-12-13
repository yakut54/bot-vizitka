import logging
from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import cancel_menu
from app.bot.states import MAX_TEXT

logger = logging.getLogger(__name__)


async def send_text(
    ctx: BotContext,
    chat_id: int,
    text: str,
    keyboard: dict[str, Any] | None = None,
) -> None:
    try:
        await ctx.client.send_message(chat_id, text[:MAX_TEXT], keyboard)
    except Exception:
        logger.exception("Failed to send message to chat %s", chat_id)


async def answer(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    text: str,
    keyboard: dict[str, Any] | None = None,
) -> None:
    try:
        await ctx.client.answer_callback(callback_id, text[:MAX_TEXT], keyboard)
    except Exception:
        logger.exception("Failed to answer callback %s", callback_id)
        await send_text(ctx, chat_id, text, keyboard)


async def ask(ctx: BotContext, chat_id: int, text: str) -> None:
    await send_text(ctx, chat_id, text, cancel_menu())


async def notify_owner(ctx: BotContext, text: str) -> None:
    if ctx.owner_chat_id > 0:
        await send_text(ctx, ctx.owner_chat_id, text)
