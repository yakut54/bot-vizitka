from typing import Any

from app.bot.context import BotContext
from app.bot.keyboard import client_menu
from app.bot.screen import remember_card
from app.bot.send import ask, notify_owner, send_text
from app.bot.states import (
    CONTACT_MAX,
    LEAD_CONTACT,
    LEAD_NAME,
    LEAD_QUESTION,
    NAME_MAX,
    QUESTION_MAX,
)
from app.values import as_dict, as_text

PROMPT_NAME = "Как к вам обращаться? Напишите имя."
PROMPT_CONTACT = "Как с вами связаться? Телефон, @username или email."
PROMPT_QUESTION = "Опишите ваш вопрос или задачу."


async def handle_step(
    ctx: BotContext,
    chat_id: int,
    user_id: int | None,
    state: dict[str, Any],
    text: str,
) -> None:
    state_name = as_text(state.get("state")) or ""
    payload = as_dict(state.get("payload"))

    if not text:
        await ask(ctx, chat_id, "Пожалуйста, отправьте ответ текстом.")
        return

    if state_name == LEAD_NAME:
        if len(text) > NAME_MAX:
            await ask(ctx, chat_id, f"Имя — не длиннее {NAME_MAX} символов. Ещё раз.")
            return
        payload["name"] = text
        await ctx.db.set_state(chat_id, LEAD_CONTACT, payload)
        await ask(ctx, chat_id, PROMPT_CONTACT)
        return

    if state_name == LEAD_CONTACT:
        if len(text) > CONTACT_MAX:
            await ask(ctx, chat_id, f"Контакт — не длиннее {CONTACT_MAX} символов. Ещё раз.")
            return
        payload["contact"] = text
        await ctx.db.set_state(chat_id, LEAD_QUESTION, payload)
        await ask(ctx, chat_id, PROMPT_QUESTION)
        return

    if state_name == LEAD_QUESTION:
        if len(text) > QUESTION_MAX:
            await ask(ctx, chat_id, f"Вопрос — не длиннее {QUESTION_MAX} символов. Ещё раз.")
            return
        name = as_text(payload.get("name")) or ""
        contact = as_text(payload.get("contact")) or ""
        lead_id = await ctx.db.create_lead(chat_id, user_id, name, contact, text)
        await ctx.db.clear_state(chat_id)
        business = await ctx.db.get_business()
        mid = await send_text(
            ctx,
            chat_id,
            f"Спасибо! Заявка №{lead_id} принята. Свяжемся с вами в ближайшее время.",
            client_menu(business),
        )
        await remember_card(ctx, chat_id, mid)
        await notify_owner(
            ctx,
            f"Новая заявка №{lead_id}\n\nИмя: {name}\nКонтакт: {contact}\nВопрос: {text}",
        )
