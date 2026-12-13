from collections.abc import Iterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        database_url="postgresql://test:test@localhost:5432/test",
        max_bot_token=SecretStr("test-token"),
        max_webhook_secret=SecretStr("test-secret"),
        max_api_url="https://platform-api2.max.ru",
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with (
        patch("app.main.Database.connect", new=AsyncMock()),
        patch("app.main.Database.close", new=AsyncMock()),
    ):
        with TestClient(create_app(settings)) as test_client:
            yield test_client
