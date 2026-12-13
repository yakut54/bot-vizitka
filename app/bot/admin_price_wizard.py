from typing import Any

from app.bot.admin_price import BACK, open_menu
from app.bot.context import BotContext
from app.bot.handover import handover
from app.bot.keyboard import back_menu, price_menu
from app.bot.screen import mid_of, show_prompt
from app.bot.states import PRICE_DESC, PRICE_PRICE, PRICE_SCREEN, PRICE_TITLE
from app.values import as_dict, as_text, unquote

PROMPT_PRICE = "Шаг 2 из 3. Цена? Если её нет — отправьте -"
PROMPT_DESC = "Шаг 3 из 3. Описание? Если не нужно — отправьте -"
TITLE_MAX = 100
PRICE_MAX = 50
DESC_MAX = 300


async def ask_step(
    ctx: BotContext,
    chat_id: int,
    state: dict[str, Any],
    state_name: str,
    prompt: str,
    extra: dict[str, Any],
) -> None:
    payload = as_dict(state.get("payload"))
    updated = {"title": payload.get("title", ""), "price": payload.get("price", "")}
    updated.update(extra)
    await show_prompt(
        ctx,
        chat_id,
        text=prompt,
        keyboard=back_menu(BACK),
        state=state_name,
        mid=mid_of(state),
        screen=PRICE_SCREEN,
        extra=updated,
    )


async def handle_text(
    ctx: BotContext,
    chat_id: int,
    state_name: str,
    state: dict[str, Any],
    text: str,
) -> None:
    payload = as_dict(state.get("payload"))
    mid = mid_of(state)
    text = unquote(text)

    if state_name == PRICE_TITLE:
        if not text or text == "-" or len(text) > TITLE_MAX:
            await show_prompt(
                ctx,
                chat_id,
                text=f"Название — от 1 до {TITLE_MAX} символов. Ещё раз.",
                keyboard=back_menu(BACK),
                state=PRICE_TITLE,
                mid=mid,
                screen=PRICE_SCREEN,
            )
            return
        await ask_step(ctx, chat_id, state, PRICE_PRICE, PROMPT_PRICE, {"title": text})
        return

    if state_name == PRICE_PRICE:
        price = "" if text == "-" else text
        if len(price) > PRICE_MAX:
            await show_prompt(
                ctx,
                chat_id,
                text=f"Цена — не длиннее {PRICE_MAX} символов. Ещё раз.",
                keyboard=back_menu(BACK),
                state=PRICE_PRICE,
                mid=mid,
                screen=PRICE_SCREEN,
                extra={"title": payload.get("title", "")},
            )
            return
        await ask_step(ctx, chat_id, state, PRICE_DESC, PROMPT_DESC, {"price": price})
        return

    if state_name == PRICE_DESC:
        description = "" if text == "-" else text
        if len(description) > DESC_MAX:
            await show_prompt(
                ctx,
                chat_id,
                text=f"Описание — не длиннее {DESC_MAX} символов. Ещё раз.",
                keyboard=back_menu(BACK),
                state=PRICE_DESC,
                mid=mid,
                screen=PRICE_SCREEN,
                extra={
                    "title": payload.get("title", ""),
                    "price": payload.get("price", ""),
                },
            )
            return
        title = as_text(payload.get("title")) or ""
        price = as_text(payload.get("price")) or ""
        service_id = await ctx.db.add_service(title, price, description)
        await open_menu(ctx, chat_id, mid=mid, note=f"Услуга №{service_id} добавлена.")
        await handover(
            ctx, chat_id, f"Услуга №{service_id} добавлена.", price_menu(), screen=PRICE_SCREEN
        )
        return

    await open_menu(ctx, chat_id, mid=mid)
