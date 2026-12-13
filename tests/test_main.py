from collections.abc import Iterator
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app, get_application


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


def test_application_factory_does_not_load_settings_on_import() -> None:
    application = get_application()

    assert application.title == "Bot Vizitka API"


def test_root(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"service": "bot-vizitka", "status": "ok"}


def test_healthz(client: TestClient) -> None:
    with patch("app.main.Database.ping", new=AsyncMock()):
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_healthz_returns_503_when_database_is_unavailable(client: TestClient) -> None:
    with patch("app.main.Database.ping", new=AsyncMock(side_effect=RuntimeError("down"))):
        response = client.get("/healthz")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}


def test_webhook_rejects_invalid_secret(client: TestClient) -> None:
    response = client.post("/webhook", json={"event": "test"})

    assert response.status_code == 403


def test_webhook_accepts_valid_secret(client: TestClient) -> None:
    response = client.post(
        "/webhook",
        json={"event": "test"},
        headers={"X-Max-Bot-Api-Secret": "test-secret"},
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True}
