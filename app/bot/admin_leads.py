from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import leads_menu
from app.bot.send import answer, send_text


def leads_text(leads: list[dict[str, Any]]) -> str:
    if not leads:
        return "Заявок пока нет."
    lines = ["Последние заявки:"]
    for lead in leads:
        lines.append(
            f"№{lead['id']} [{lead['status']}] {lead['name']}, "
            f"{lead['contact']}: {lead['question']}",
        )
    return "\n".join(lines)


async def show(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None = None,
) -> None:
    leads = await ctx.db.list_leads(5)
    text = leads_text(leads)
    menu = leads_menu(leads)
    if callback_id is None:
        await send_text(ctx, chat_id, text, menu)
        return
    await answer(ctx, chat_id, callback_id, text, menu)


async def close(ctx: BotContext, chat_id: int, callback_id: str, raw_id: str) -> None:
    try:
        lead_id = int(raw_id)
    except ValueError:
        await answer(ctx, chat_id, callback_id, "Некорректный номер заявки.")
        return
    await ctx.db.close_lead(lead_id)
    await show(ctx, chat_id, callback_id)


async def show_after_command(ctx: BotContext, chat_id: int) -> None:
    await show(ctx, chat_id)


async def close_from_command(ctx: BotContext, chat_id: int, argument: str) -> None:
    try:
        lead_id = int(argument)
    except ValueError:
        await send_text(ctx, chat_id, "Формат: /lead_done <id>")
        return
    closed = await ctx.db.close_lead(lead_id)
    await send_text(
        ctx,
        chat_id,
        "Заявка закрыта." if closed else "Заявка не найдена или уже закрыта.",
    )
