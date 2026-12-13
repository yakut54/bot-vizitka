from typing import Any

from app.bot.context import BotContext
from app.bot.send import answer, edit_screen, send_text
from app.bot.states import ADMIN_MENU, ADMIN_STATES, OWNER_CARD, ROOT_SCREEN
from app.values import as_dict, as_text


def admin_mid(state: dict[str, Any] | None) -> str | None:
    if state is None:
        return None
    if (as_text(state.get("state")) or "") not in ADMIN_STATES:
        return None
    return mid_of(state)


async def remember_card(ctx: BotContext, chat_id: int, mid: str | None) -> None:
    if not ctx.is_owner(chat_id) or mid is None:
        return
    await ctx.db.set_state(chat_id, OWNER_CARD, {"mid": mid})


def mid_of(state: dict[str, Any] | None) -> str | None:
    if state is None:
        return None
    return as_text(as_dict(state.get("payload")).get("mid"))


async def remember(
    ctx: BotContext,
    chat_id: int,
    state: str,
    mid: str | None,
    extra: dict[str, Any] | None = None,
    screen: str = ROOT_SCREEN,
) -> None:
    payload: dict[str, Any] = {"mid": mid, "screen": screen}
    payload.update(extra or {})
    await ctx.db.set_state(chat_id, state, payload)


async def render(
    ctx: BotContext,
    chat_id: int,
    text: str,
    keyboard: dict[str, Any],
    *,
    callback_id: str | None = None,
    mid: str | None = None,
    state: str = ADMIN_MENU,
    screen: str = ROOT_SCREEN,
    extra: dict[str, Any] | None = None,
) -> None:
    if callback_id is not None:
        mid = await answer(ctx, chat_id, callback_id, text, keyboard, mid)
    elif mid is not None:
        mid = await edit_screen(ctx, chat_id, mid, text, keyboard)
    else:
        mid = await send_text(ctx, chat_id, text, keyboard)
    await remember(ctx, chat_id, state, mid, extra, screen)


async def show_prompt(
    ctx: BotContext,
    chat_id: int,
    *,
    text: str,
    keyboard: dict[str, Any],
    state: str,
    mid: str | None,
    screen: str = ROOT_SCREEN,
    extra: dict[str, Any] | None = None,
) -> None:
    new_mid = await edit_screen(ctx, chat_id, mid, text, keyboard)
    await remember(ctx, chat_id, state, new_mid, extra, screen)
