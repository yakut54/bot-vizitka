import logging
from typing import Any
from urllib.parse import quote

from app.bot.context import BotContext
from app.bot.keyboard import callback, client_menu, keyboard, link
from app.bot.screen import remember_card
from app.bot.send import send_text
from app.values import MAX_TEXT, as_text, safe_url

logger = logging.getLogger(__name__)


def card_text(business: dict[str, Any]) -> str:
    name = as_text(business.get("name")) or "Визитка"
    description = as_text(business.get("description")) or ""
    return f"{name}\n\n{description}".strip()


def contacts_text(business: dict[str, Any]) -> str:
    lines = []
    phone = as_text(business.get("phone")) or ""
    address = as_text(business.get("address")) or ""
    working_hours = as_text(business.get("working_hours")) or ""
    website = safe_url(as_text(business.get("website")) or "")
    if phone:
        lines.append(f"Телефон: {phone}")
    if address:
        lines.append(f"Адрес: {address}")
    if working_hours:
        lines.append(f"Часы работы: {working_hours}")
    if website:
        lines.append(f"Сайт: {website}")
    if not lines:
        return "Контакты пока не заполнены."
    return "Контакты:\n\n" + "\n".join(lines)


def route_view(business: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    address = as_text(business.get("address")) or ""
    back_row = [callback("Назад", "back")]
    if not address:
        return "Адрес пока не указан.", keyboard([back_row])
    maps_url = f"https://yandex.ru/maps/?text={quote(address)}"
    rows = [[link("Открыть на карте", maps_url)], back_row]
    return f"Как добраться:\n\n{address}", keyboard(rows)


async def price_text(ctx: BotContext) -> str:
    services = await ctx.db.list_services()
    if not services:
        return "Прайс пока не заполнен."
    lines = ["Прайс:"]
    for service in services:
        title = as_text(service.get("title")) or ""
        price = as_text(service.get("price")) or ""
        description = as_text(service.get("description")) or ""
        line = f"• {title}"
        if price:
            line += f" — {price}"
        if description:
            line += f"\n  {description}"
        lines.append(line)
    return trim(lines)


def trim(lines: list[str]) -> str:
    text = "\n".join(lines)
    if len(text) <= MAX_TEXT:
        return text
    while lines and len("\n".join(lines)) > MAX_TEXT - 3:
        lines.pop()
    lines.append("…")
    return "\n".join(lines)


async def send_card(ctx: BotContext, chat_id: int) -> None:
    business = await ctx.db.get_business()
    mid = await send_text(
        ctx,
        chat_id,
        card_text(business),
        client_menu(business),
    )
    await remember_card(ctx, chat_id, mid)


async def detach_card(ctx: BotContext, mid: str | None) -> None:
    if not mid:
        return
    business = await ctx.db.get_business()
    try:
        await ctx.client.edit_message(mid, card_text(business))
    except Exception:
        logger.exception("Failed to detach card keyboard in message %s", mid)
