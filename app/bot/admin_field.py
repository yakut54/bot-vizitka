from typing import Any

from app.bot.admin_root import preview, show_menu
from app.bot.context import BotContext
from app.bot.keyboard import admin_menu, back_menu
from app.bot.screen import mid_of, show_prompt
from app.bot.send import answer, send_text
from app.bot.states import ADMIN_SET, FIELD_LABELS, ROOT_SCREEN
from app.bot.validate import prepare
from app.values import as_dict, as_text

PROMPT_VALUE = "Введите новое значение: {label}.\nСейчас: {value}\nЧтобы очистить — отправьте -."


async def prompt_field(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    field: str,
    mid: str | None,
) -> None:
    label = FIELD_LABELS.get(field)
    if label is None:
        await show_menu(ctx, chat_id, callback_id, mid)
        return
    business = await ctx.db.get_business()
    value = preview(as_text(business.get(field)) or "") or "—"
    screen_mid = await answer(
        ctx,
        chat_id,
        callback_id,
        PROMPT_VALUE.format(label=label, value=value),
        back_menu("admin:back"),
        mid,
    )
    await ctx.db.set_state(
        chat_id,
        ADMIN_SET,
        {"mid": screen_mid, "screen": ROOT_SCREEN, "field": field},
    )


async def handle_set_value(
    ctx: BotContext,
    chat_id: int,
    state: dict[str, Any],
    text: str,
) -> None:
    payload = as_dict(state.get("payload"))
    field = as_text(payload.get("field")) or ""
    mid = mid_of(state)
    if field not in FIELD_LABELS:
        await show_menu(ctx, chat_id, mid=mid)
        return

    value = "" if text == "-" else None
    if text != "-":
        prepared, error = prepare(field, text)
        if prepared is None:
            await ask_field(ctx, chat_id, mid, field, error or "")
            return
        value = prepared

    if not value:
        await ctx.db.update_business(field, "")
        await show_menu(ctx, chat_id, mid=mid, note=f"{FIELD_LABELS[field]} очищено.")
        await send_text(ctx, chat_id, f"{FIELD_LABELS[field]} очищено.", admin_menu())
        return
    await ctx.db.update_business(field, value)
    note = f"{FIELD_LABELS[field]} сохранено: {value}"
    await show_menu(ctx, chat_id, mid=mid, note=note)
    await send_text(ctx, chat_id, note, admin_menu())


async def ask_field(
    ctx: BotContext,
    chat_id: int,
    mid: str | None,
    field: str,
    note: str,
) -> None:
    business = await ctx.db.get_business()
    value = preview(as_text(business.get(field)) or "") or "—"
    text = f"{note}\n\n" + PROMPT_VALUE.format(
        label=FIELD_LABELS[field],
        value=value,
    )
    await show_prompt(
        ctx,
        chat_id,
        text=text,
        keyboard=back_menu("admin:back"),
        state=ADMIN_SET,
        mid=mid,
        extra={"field": field},
    )
