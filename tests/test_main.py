from collections.abc import Iterator
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app, get_application

UPDATE: dict[str, Any] = {
    "update_type": "message_created",
    "timestamp": 1700000000000,
    "chat_id": 10,
    "message": {
        "sender": {"user_id": 20},
        "body": {"mid": "mid.1", "text": "Привет"},
    },
}
WEBHOOK_HEADERS = {"X-Max-Bot-Api-Secret": "test-secret"}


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
    response = client.post("/webhook", json=UPDATE)

    assert response.status_code == 403


def test_webhook_saves_and_processes_valid_update(client: TestClient) -> None:
    save_update = AsyncMock(return_value=True)
    handle_update = AsyncMock()

    with (
        patch("app.main.Database.save_update", new=save_update),
        patch("app.main.BotService.handle_update", new=handle_update),
    ):
        response = client.post("/webhook", json=UPDATE, headers=WEBHOOK_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    save_update.assert_awaited_once_with(UPDATE)
    handle_update.assert_awaited_once_with(UPDATE)


def test_webhook_does_not_process_duplicate_update(client: TestClient) -> None:
    handle_update = AsyncMock()

    with (
        patch("app.main.Database.save_update", new=AsyncMock(return_value=False)),
        patch("app.main.BotService.handle_update", new=handle_update),
    ):
        response = client.post("/webhook", json=UPDATE, headers=WEBHOOK_HEADERS)

    assert response.status_code == 200
    handle_update.assert_not_awaited()


def test_webhook_returns_ok_when_bot_processing_fails(client: TestClient) -> None:
    with (
        patch("app.main.Database.save_update", new=AsyncMock(return_value=True)),
        patch(
            "app.main.BotService.handle_update",
            new=AsyncMock(side_effect=RuntimeError("max api is down")),
        ),
    ):
        response = client.post("/webhook", json=UPDATE, headers=WEBHOOK_HEADERS)

    assert response.status_code == 200
    assert response.json() == {"ok": True}


def test_webhook_rejects_invalid_json(client: TestClient) -> None:
    response = client.post(
        "/webhook",
        content=b"{not json",
        headers={**WEBHOOK_HEADERS, "Content-Type": "application/json"},
    )

    assert response.status_code == 400


def test_webhook_rejects_non_object_payload(client: TestClient) -> None:
    response = client.post("/webhook", json=[1, 2], headers=WEBHOOK_HEADERS)

    assert response.status_code == 400


def test_webhook_rejects_update_without_type(client: TestClient) -> None:
    with patch(
        "app.main.Database.save_update",
        new=AsyncMock(side_effect=ValueError("update_type is required")),
    ):
        response = client.post("/webhook", json={"timestamp": 1}, headers=WEBHOOK_HEADERS)

    assert response.status_code == 400


def test_webhook_returns_503_when_database_fails(client: TestClient) -> None:
    handle_update = AsyncMock()

    with (
        patch(
            "app.main.Database.save_update",
            new=AsyncMock(side_effect=RuntimeError("down")),
        ),
        patch("app.main.BotService.handle_update", new=handle_update),
    ):
        response = client.post("/webhook", json=UPDATE, headers=WEBHOOK_HEADERS)

    assert response.status_code == 503
    handle_update.assert_not_awaited()
