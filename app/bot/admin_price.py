from app.bot.admin_price_list import confirm_delete, delete_service, show_list
from app.bot.context import BotContext
from app.bot.keyboard import back_menu, price_menu
from app.bot.screen import render
from app.bot.send import answer
from app.bot.states import PRICE_SCREEN, PRICE_TITLE

MENU_TEXT = "Прайс. Выберите действие."
PROMPT_TITLE = "Шаг 1 из 3. Название услуги?"
BACK = "admin:price:quit"


async def open_menu(
    ctx: BotContext,
    chat_id: int,
    callback_id: str | None = None,
    mid: str | None = None,
    note: str | None = None,
) -> None:
    services = await ctx.db.list_services()
    text = f"{MENU_TEXT}\n\nУслуг: {len(services)}"
    if note:
        text = f"{note}\n\n{text}"
    await render(
        ctx,
        chat_id,
        text,
        price_menu(),
        callback_id=callback_id,
        mid=mid,
        screen=PRICE_SCREEN,
    )


async def start_wizard(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    mid: str | None,
) -> None:
    await ctx.db.set_state(chat_id, PRICE_TITLE, {"mid": mid, "screen": PRICE_SCREEN})
    await answer(ctx, chat_id, callback_id, PROMPT_TITLE, back_menu(BACK), mid)


async def handle_callback(
    ctx: BotContext,
    chat_id: int,
    callback_id: str,
    action: str,
    mid: str | None = None,
) -> None:
    if action == "add":
        await start_wizard(ctx, chat_id, callback_id, mid)
        return
    if action == "list":
        await show_list(ctx, chat_id, callback_id, mid)
        return
    if action.startswith("del:"):
        await confirm_delete(ctx, chat_id, callback_id, action.removeprefix("del:"), mid)
        return
    if action.startswith("delok:"):
        await delete_service(ctx, chat_id, callback_id, action.removeprefix("delok:"), mid)
        return
    await open_menu(ctx, chat_id, callback_id, mid)
