from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import NotFoundError, register_exception_handlers


def _app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/missing")
    def missing() -> None:
        raise NotFoundError("Table not found", {"table": "nope"})

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("postgresql://secret@host leaked?")

    @app.get("/typed/{n}")
    def typed(n: int) -> int:
        return n

    return app


def test_app_error_uses_envelope() -> None:
    resp = TestClient(_app()).get("/missing")
    assert resp.status_code == 404
    assert resp.json() == {
        "error": {"code": "NOT_FOUND", "message": "Table not found", "details": {"table": "nope"}}
    }


def test_unhandled_error_hides_internals() -> None:
    resp = TestClient(_app(), raise_server_exceptions=False).get("/boom")
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in resp.text


def test_request_validation_uses_envelope() -> None:
    resp = TestClient(_app()).get("/typed/abc")
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
