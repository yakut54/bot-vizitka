import logging
from typing import Any

from app.bot.admin import handle_command
from app.bot.admin_menu import show_menu as show_admin_menu
from app.bot.admin_root import HINT as ADMIN_HINT
from app.bot.admin_state import handle_state as handle_admin_state
from app.bot.callbacks import handle_callback
from app.bot.context import BotContext
from app.bot.handover import handover
from app.bot.keyboard import admin_menu, client_menu
from app.bot.lead import handle_step
from app.bot.locks import ChatLocks
from app.bot.screen import mid_of
from app.bot.send import send_text
from app.bot.states import ADMIN_MENU, ADMIN_STATES, LEAD_STATES
from app.bot.views import send_card
from app.db import Database
from app.max_client import MaxClient
from app.values import as_dict, as_int, as_text, resolve_chat_id

logger = logging.getLogger(__name__)


class BotService:
    def __init__(
        self,
        database: Database,
        client: MaxClient,
        owner_chat_id: int = 0,
    ) -> None:
        self._ctx = BotContext(db=database, client=client, owner_chat_id=owner_chat_id)
        self._locks = ChatLocks()

    async def handle_update(self, update: dict[str, Any]) -> None:
        update_type = as_text(update.get("update_type"))
        chat_id = resolve_chat_id(update)
        if update_type is None or chat_id is None:
            logger.warning("Skipping update without chat_id: update_type=%s", update_type)
            return

        if update_type == "bot_started":
            await self._ctx.db.clear_state(chat_id)
            await send_card(self._ctx, chat_id)
            return

        if update_type == "message_callback":
            async with self._locks(chat_id):
                await handle_callback(self._ctx, update, chat_id)
            return

        if update_type == "message_created":
            async with self._locks(chat_id):
                await self._handle_message(update, chat_id)

    async def _handle_message(self, update: dict[str, Any], chat_id: int) -> None:
        message = as_dict(update.get("message"))
        sender = as_dict(message.get("sender"))
        if sender.get("is_bot") is True:
            return

        body = as_dict(message.get("body"))
        text = (as_text(body.get("text")) or "").strip()
        user_id = as_int(sender.get("user_id"))
        normalized = text.lower()
        ctx = self._ctx

        if normalized in {"/start", "/help", "начать"}:
            await ctx.db.clear_state(chat_id)
            await send_card(ctx, chat_id)
            return

        if normalized in {"/cancel", "отмена"}:
            state = await ctx.db.get_state(chat_id)
            if state is not None and ctx.is_owner(chat_id):
                state_name = as_text(state.get("state")) or ""
                if state_name in ADMIN_STATES:
                    await show_admin_menu(ctx, chat_id, mid=mid_of(state))
                    return
            await ctx.db.clear_state(chat_id)
            await send_card(ctx, chat_id)
            return

        if normalized == "/id":
            user_part = str(user_id) if user_id is not None else "нет"
            await send_text(ctx, chat_id, f"chat_id: {chat_id}\nuser_id: {user_part}")
            return

        state = await ctx.db.get_state(chat_id)
        if state is not None:
            state_name = as_text(state.get("state")) or ""
            if state_name == ADMIN_MENU:
                if not text.startswith("/"):
                    if ctx.is_owner(chat_id):
                        await handover(ctx, chat_id, ADMIN_HINT, admin_menu())
                    else:
                        await ctx.db.clear_state(chat_id)
                    return
            elif state_name in LEAD_STATES:
                await handle_step(ctx, chat_id, user_id, state, text)
                return
            elif state_name in ADMIN_STATES:
                await handle_admin_state(ctx, chat_id, state_name, state, text)
                return

        if text.startswith("/"):
            await handle_command(ctx, chat_id, text)
            return

        business = await ctx.db.get_business()
        await send_text(
            ctx,
            chat_id,
            "Выберите действие на клавиатуре или напишите /start.",
            client_menu(business),
        )
