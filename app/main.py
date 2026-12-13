import logging
import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request

from app.bot import BotService
from app.config import Settings, get_settings
from app.db import Database
from app.max_client import MaxClient

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        resolved_settings = settings or get_settings()
        database = Database(resolved_settings.database_url)
        max_client = MaxClient(
            base_url=resolved_settings.max_api_url,
            token=resolved_settings.max_bot_token.get_secret_value(),
            timeout=resolved_settings.max_api_timeout_seconds,
        )
        bot = BotService(
            database=database,
            client=max_client,
            owner_chat_id=resolved_settings.max_owner_chat_id,
        )
        application.state.settings = resolved_settings
        application.state.database = database
        application.state.bot = bot

        await database.connect()
        yield
        await database.close()

    application = FastAPI(
        title="Bot Vizitka API",
        version="0.1.0",
        lifespan=lifespan,
    )

    @application.get("/")
    async def root() -> dict[str, str]:
        return {"service": "bot-vizitka", "status": "ok"}

    @application.get("/healthz")
    async def healthz(request: Request) -> dict[str, str]:
        database: Database = request.app.state.database
        try:
            await database.ping()
        except Exception as exc:
            raise HTTPException(status_code=503, detail="Database is unavailable") from exc
        return {"status": "ok", "database": "ok"}

    @application.get("/api/max/me")
    async def max_me(request: Request) -> dict[str, Any]:
        resolved_settings: Settings = request.app.state.settings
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

    @application.post("/webhook")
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
            payload.get("chat_id"),
        )

        if saved:
            bot: BotService = request.app.state.bot
            try:
                await bot.handle_update(payload)
            except Exception:
                logger.exception(
                    "Failed to process update_type=%s chat_id=%s",
                    payload.get("update_type"),
                    payload.get("chat_id"),
                )

        return {"ok": True}

    return application


def get_application() -> FastAPI:
    return create_app()
