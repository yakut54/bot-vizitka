from app.bot.admin_help import OWNER_COMMANDS, unknown_text
from app.bot.admin_leads import close_from_command, show_after_command
from app.bot.admin_menu import show_menu
from app.bot.admin_price_wizard import DESC_MAX, PRICE_MAX, TITLE_MAX
from app.bot.context import BotContext
from app.bot.screen import admin_mid, mid_of
from app.bot.send import send_text
from app.bot.states import FIELD_ALIASES, FIELD_MAX, OWNER_CARD
from app.bot.views import detach_card, price_text, send_card
from app.values import as_text, unquote

NO_OWNER = "Владелец ещё не настроен. Отправьте /id и укажите chat_id в MAX_OWNER_CHAT_ID."
DENIED = "Команда доступна только владельцу."
PRICE_FORMAT = "Формат: /price list, /price add Название | Цена | Описание, /price del <id>"
SET_FORMAT = "Формат: /set поле значение, например /set телефон +7 900 000-00-00"
SET_FIELDS = "Поля: название, описание, адрес, телефон, сайт, часы"


async def handle_command(ctx: BotContext, chat_id: int, text: str) -> None:
    command, _, argument = text.partition(" ")
    command = command.lower()
    argument = argument.strip()

    if command == "/admin":
        if ctx.owner_chat_id <= 0:
            await send_text(ctx, chat_id, NO_OWNER)
            return
        if not ctx.is_owner(chat_id):
            await send_text(ctx, chat_id, DENIED)
            return
        state = await ctx.db.get_state(chat_id)
        state_name = as_text(state.get("state")) if state else ""
        if state_name == OWNER_CARD:
            await detach_card(ctx, mid_of(state))
        await show_menu(ctx, chat_id, mid=admin_mid(state))
        return

    if not ctx.is_owner(chat_id):
        await send_text(ctx, chat_id, "Неизвестная команда. Напишите /start.")
        return

    if command == "/set":
        await set_field(ctx, chat_id, argument)
        return
    if command == "/price":
        await price_command(ctx, chat_id, argument)
        return
    if command == "/leads":
        await show_after_command(ctx, chat_id)
        return
    if command == "/lead_done":
        await close_from_command(ctx, chat_id, argument)
        return

    await send_text(ctx, chat_id, unknown_text(command, OWNER_COMMANDS))


async def set_field(ctx: BotContext, chat_id: int, argument: str) -> None:
    if not argument:
        await send_text(ctx, chat_id, SET_FORMAT)
        return
    field, _, value = argument.partition(" ")
    key = FIELD_ALIASES.get(field.lower())
    if key is None:
        await send_text(ctx, chat_id, f"Неизвестное поле «{field}».\n\n{SET_FIELDS}")
        return

    value = unquote(value)
    if key == "name" and not value:
        await send_text(ctx, chat_id, "Название не может быть пустым.")
        return
    if len(value) > FIELD_MAX:
        await send_text(
            ctx,
            chat_id,
            f"Слишком длинное значение, максимум {FIELD_MAX} символов.",
        )
        return

    await ctx.db.update_business(key, value)
    state = await ctx.db.get_state(chat_id)
    mid = mid_of(state) if state is not None else None
    if mid is not None:
        await show_menu(ctx, chat_id, mid=mid, note="Сохранено.")
        return
    await send_text(ctx, chat_id, "Сохранено.")
    await send_card(ctx, chat_id)


async def price_command(ctx: BotContext, chat_id: int, argument: str) -> None:
    subcommand, _, rest = argument.partition(" ")
    subcommand = subcommand.lower()
    rest = rest.strip()

    if not argument or subcommand == "list":
        await send_text(ctx, chat_id, await price_text(ctx))
        return
    if subcommand == "add":
        await add_service(ctx, chat_id, rest)
        return
    if subcommand == "del":
        await delete_service(ctx, chat_id, rest)
        return

    await send_text(ctx, chat_id, PRICE_FORMAT)


async def add_service(ctx: BotContext, chat_id: int, rest: str) -> None:
    parts = [part.strip() for part in rest.split("|")]
    title = parts[0]
    price = parts[1] if len(parts) > 1 else ""
    description = parts[2] if len(parts) > 2 else ""

    if not title:
        await send_text(ctx, chat_id, "Формат: /price add Название | Цена | Описание")
        return
    if len(title) > TITLE_MAX or len(price) > PRICE_MAX or len(description) > DESC_MAX:
        await send_text(ctx, chat_id, "Слишком длинное значение.")
        return

    service_id = await ctx.db.add_service(title, price, description)
    await send_text(ctx, chat_id, f"Услуга №{service_id} добавлена.")


async def delete_service(ctx: BotContext, chat_id: int, rest: str) -> None:
    try:
        service_id = int(rest)
    except ValueError:
        await send_text(ctx, chat_id, "Формат: /price del <id>")
        return

    deleted = await ctx.db.delete_service(service_id)
    await send_text(ctx, chat_id, "Удалено." if deleted else "Услуга не найдена.")
