from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import Engine

from app.api.deps import get_db_pinger
from app.db.engines import get_app_engine, get_readonly_engine


def _client_with(client: TestClient, ping: Callable[[Engine], bool]) -> TestClient:
    app = client.app
    app.dependency_overrides[get_db_pinger] = lambda: ping  # type: ignore[attr-defined]
    return client


def test_health_ok_when_both_databases_answer(client: TestClient) -> None:
    resp = _client_with(client, lambda _e: True).get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["demo_db"] == "ok" and body["app_db"] == "ok"


def test_health_degraded_returns_503(client: TestClient) -> None:
    readonly = get_readonly_engine()
    resp = _client_with(client, lambda e: e is not readonly).get("/api/v1/health")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "degraded"
    assert body["demo_db"] == "unavailable"
    assert body["app_db"] == "ok"
    assert get_app_engine() is not readonly


def test_health_never_exposes_secrets(client: TestClient) -> None:
    text = _client_with(client, lambda _e: True).get("/api/v1/health").text
    assert "postgresql" not in text
    assert "password" not in text.lower()


def test_settings_never_returns_keys(client: TestClient) -> None:
    resp = client.get("/api/v1/settings")
    assert resp.status_code == 200
    body = resp.json()
    assert {p["name"] for p in body["providers"]} == {"openai", "gemini"}
    assert "key" not in resp.text.lower().replace("keys", "")
