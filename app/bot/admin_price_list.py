from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import confirm_delete_menu, price_list_menu
from app.bot.screen import render
from app.bot.states import PRICE_SCREEN
from app.values import as_text, clip


def list_text(services: list[dict[str, Any]]) -> str:
    if not services:
        return "Прайс пока не заполнен. Добавьте первую услугу."
    lines = ["Прайс. Нажмите «Удалить», чтобы убрать услугу.", ""]
    for service in services:
        service_id = service.get("id", 0)
        title = as_text(service.get("title")) or "без названия"
        line = f"№{service_id} {title}"
        price = as_text(service.get("price")) or ""
        if price:
            line += f" — {price}"
        lines.append(line)
    return "\n".join(lines)


async def show_list(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None,
    mid: str | None,
    note: str | None = None,
) -> None:
    services = await ctx.db.list_services()
    text = list_text(services)
    if note:
        text = f"{note}\n\n{text}"
    await render(
        ctx,
        chat_id,
        text,
        price_list_menu(services),
        callback_id=callback_id,
        mid=mid,
        screen=PRICE_SCREEN,
    )


async def confirm_delete(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    raw_id: str,
    mid: str | None,
) -> None:
    try:
        service_id = int(raw_id)
    except ValueError:
        await show_list(ctx, chat_id, callback_id, mid, "Некорректный номер услуги.")
        return
    services = await ctx.db.list_services()
    service = next((item for item in services if item.get("id") == service_id), None)
    if service is None:
        await show_list(ctx, chat_id, callback_id, mid, "Услуга не найдена.")
        return
    title = clip(as_text(service.get("title")) or "", 60)
    await render(
        ctx,
        chat_id,
        f"Удалить услугу «{title}»?",
        confirm_delete_menu(service_id),
        callback_id=callback_id,
        mid=mid,
        screen=PRICE_SCREEN,
    )


async def delete_service(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    raw_id: str,
    mid: str | None,
) -> None:
    try:
        service_id = int(raw_id)
    except ValueError:
        await show_list(ctx, chat_id, callback_id, mid, "Некорректный номер услуги.")
        return
    deleted = await ctx.db.delete_service(service_id)
    note = "Удалено." if deleted else "Услуга не найдена."
    await show_list(ctx, chat_id, callback_id, mid, note)
