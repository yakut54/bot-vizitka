from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import admin_menu
from app.bot.screen import render
from app.bot.states import FIELD_LABELS, ROOT_SCREEN
from app.values import as_text

TITLE = "Управление визиткой"
VALUE_PREVIEW = 60
HINT = "В настройках введите команду или выберите кнопку: /set поле значение, /price, /leads"


def preview(value: str) -> str:
    flat = " ".join(value.split())
    if len(flat) <= VALUE_PREVIEW:
        return flat
    return flat[: VALUE_PREVIEW - 1] + "…"


def menu_text(business: dict[str, Any], note: str | None = None) -> str:
    lines = [TITLE, ""]
    for field, label in FIELD_LABELS.items():
        value = preview(as_text(business.get(field)) or "")
        lines.append(f"{label}: {value or '— не заполнено'}")
    lines += ["", "Команды: /set поле значение, /price, /leads"]
    text = "\n".join(lines)
    return f"{note}\n\n{text}" if note else text


async def show_menu(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None = None,
    mid: str | None = None,
    note: str | None = None,
) -> None:
    business = await ctx.db.get_business()
    await render(
        ctx,
        chat_id,
        menu_text(business, note),
        admin_menu(),
        callback_id=callback_id,
        mid=mid,
        screen=ROOT_SCREEN,
    )
