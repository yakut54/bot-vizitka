from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import get_application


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
