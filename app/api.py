import logging
import secrets
from typing import Any

import httpx
from fastapi import APIRouter, Header, HTTPException, Request

from app.bot import BotService
from app.config import Settings
from app.db import Database
from app.values import resolve_chat_id

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/")
async def root() -> dict[str, str]:
    return {"service": "bot-vizitka", "status": "ok"}


@router.get("/healthz")
async def healthz(request: Request) -> dict[str, str]:
    database: Database = request.app.state.database
    try:
        await database.ping()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc
    return {"status": "ok", "database": "ok"}


@router.get("/api/max/me")
async def max_me(
    request: Request,
    x_max_bot_api_secret: str | None = Header(default=None),
) -> dict[str, Any]:
    resolved_settings: Settings = request.app.state.settings
    expected_secret = resolved_settings.max_webhook_secret.get_secret_value()
    if not x_max_bot_api_secret or not secrets.compare_digest(
        x_max_bot_api_secret,
        expected_secret,
    ):
        raise HTTPException(status_code=403, detail="Invalid webhook secret")
    token = resolved_settings.max_bot_token.get_secret_value()
    try:
        async with httpx.AsyncClient(
            timeout=resolved_settings.max_api_timeout_seconds,
            follow_redirects=False,
        ) as client:
            response = await client.get(
                f"{resolved_settings.max_api_url.rstrip('/')}/me",
                headers={"Authorization": token},
            )
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="MAX API is unavailable") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=502, detail="Unexpected MAX API response")

    allowed_fields = (
        "user_id",
        "first_name",
        "name",
        "username",
        "is_bot",
        "last_activity_time",
    )
    return {field: payload[field] for field in allowed_fields if field in payload}


@router.post("/webhook")
async def webhook(
    request: Request,
    x_max_bot_api_secret: str | None = Header(default=None),
) -> dict[str, bool]:
    resolved_settings: Settings = request.app.state.settings
    expected_secret = resolved_settings.max_webhook_secret.get_secret_value()
    if not x_max_bot_api_secret or not secrets.compare_digest(
        x_max_bot_api_secret,
        expected_secret,
    ):
        raise HTTPException(status_code=403, detail="Invalid webhook secret")

    try:
        payload = await request.json()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    database: Database = request.app.state.database
    try:
        saved = await database.save_update(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid update payload") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc

    logger.info(
        "max_update saved=%s update_type=%s chat_id=%s",
        saved,
        payload.get("update_type"),
        resolve_chat_id(payload),
    )

    if saved:
        bot: BotService = request.app.state.bot
        try:
            await bot.handle_update(payload)
        except Exception:
            logger.exception(
                "Failed to process update_type=%s chat_id=%s",
                payload.get("update_type"),
                resolve_chat_id(payload),
            )

    return {"ok": True}
