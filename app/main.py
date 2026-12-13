import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import router
from app.bot import BotService
from app.config import Settings, get_settings
from app.db import Database
from app.max_client import MaxClient


def create_app(settings: Settings | None = None) -> FastAPI:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        resolved_settings = settings or get_settings()
        database = Database(
            resolved_settings.database_url,
            retention_days=resolved_settings.data_retention_days,
        )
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
        await max_client.close()

    application = FastAPI(
        title="Bot Vizitka API",
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(router)
    return application


def get_application() -> FastAPI:
    return create_app()
