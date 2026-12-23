"""/validate, /execute and /ask with a fake provider, stub schema and stub executor."""

import json

import pytest
from fastapi.testclient import TestClient

from app.ai.fake_provider import FakeProvider
from app.api.deps import get_provider_factory, get_query_executor, get_sql_validator
from app.core.errors import QueryTimeoutError
from app.models.schemas import QueryResult, ResultColumn
from app.services.sql_validator import SqlValidator


class StubExecutor:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[str] = []

    def execute(
        self, sql: str, timeout_ms: int | None = None, max_rows: int | None = None
    ) -> tuple[str, QueryResult]:
        self.calls.append(sql)
        if self.error:
            raise self.error
        return "run-1", QueryResult(
            columns=[ResultColumn(name="n", type="number")],
            rows=[[1]],
            row_count=1,
            truncated=False,
            duration_ms=3,
        )


def _reply(sql: str) -> str:
    return json.dumps({"sql": sql, "explanation": "e", "confidence": 0.8})


@pytest.fixture
def executor(client: TestClient) -> StubExecutor:
    ex = StubExecutor()
    overrides = client.app.dependency_overrides  # type: ignore[attr-defined]
    overrides[get_sql_validator] = lambda: SqlValidator(["orders"], max_rows=50)
    overrides[get_query_executor] = lambda: ex
    return ex


def test_validate_ok(client: TestClient, executor: StubExecutor) -> None:
    resp = client.post("/api/v1/queries/validate", json={"sql": "select * from orders"})
    assert resp.status_code == 200
    assert resp.json() == {
        "valid": True,
        "errors": [],
        "normalized_sql": "SELECT * FROM orders LIMIT 50",
    }


def test_validate_rejects(client: TestClient, executor: StubExecutor) -> None:
    body = client.post("/api/v1/queries/validate", json={"sql": "DROP TABLE orders"}).json()
    assert body["valid"] is False and body["errors"]


def test_execute_runs_normalized_sql(client: TestClient, executor: StubExecutor) -> None:
    resp = client.post("/api/v1/queries/execute", json={"sql": "SELECT * FROM orders"})
    assert resp.status_code == 200
    assert executor.calls == ["SELECT * FROM orders LIMIT 50"]
    assert resp.json()["result"]["rows"] == [[1]]
    assert resp.json()["chart"] is None  # single number: nothing to plot


@pytest.mark.parametrize(("asked", "applied"), [(5, 5), (500, 50)])
def test_requested_max_rows_only_lowers_the_limit(
    client: TestClient, executor: StubExecutor, asked: int, applied: int
) -> None:
    client.post("/api/v1/queries/execute", json={"sql": "SELECT * FROM orders", "max_rows": asked})
    assert executor.calls == [f"SELECT * FROM orders LIMIT {applied}"]


def test_model_name_cannot_alter_provider_url(client: TestClient, executor: StubExecutor) -> None:
    body = {"question": "how many orders?", "model": "../x?key=1"}
    assert client.post("/api/v1/queries/generate", json=body).status_code == 422


def test_execute_revalidates(client: TestClient, executor: StubExecutor) -> None:
    resp = client.post("/api/v1/queries/execute", json={"sql": "DELETE FROM orders"})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "SQL_INVALID"
    assert executor.calls == []


def test_execute_timeout_is_408(client: TestClient, executor: StubExecutor) -> None:
    executor.error = QueryTimeoutError("too slow")
    resp = client.post("/api/v1/queries/execute", json={"sql": "SELECT * FROM orders"})
    assert resp.status_code == 408
    assert resp.json()["error"]["code"] == "QUERY_TIMEOUT"


def _ask(client: TestClient, reply: str) -> dict[str, object]:
    provider = FakeProvider([reply])
    client.app.dependency_overrides[get_provider_factory] = lambda: lambda *_: provider  # type: ignore[attr-defined]
    from app.api.deps import get_schema_service

    class _Schema:
        def all_details(self) -> list[object]:
            return []

    client.app.dependency_overrides[get_schema_service] = lambda: _Schema()  # type: ignore[attr-defined]
    resp = client.post("/api/v1/queries/ask", json={"question": "how many orders?"})
    assert resp.status_code == 200
    return resp.json()  # type: ignore[no-any-return]


def test_ask_ok(client: TestClient, executor: StubExecutor) -> None:
    body = _ask(client, _reply("SELECT count(*) FROM orders"))
    assert body["status"] == "ok" and body["run_id"] != "run-1"  # persisted run id
    assert executor.calls == ["SELECT COUNT(*) FROM orders LIMIT 50"]


def test_ask_invalid_sql_still_returns_sql(client: TestClient, executor: StubExecutor) -> None:
    body = _ask(client, _reply("DELETE FROM orders"))
    assert body["status"] == "invalid" and body["sql"] == "DELETE FROM orders"
    assert body["result"] is None and executor.calls == []


def test_ask_execution_error_is_200(client: TestClient, executor: StubExecutor) -> None:
    executor.error = QueryTimeoutError("too slow")
    body = _ask(client, _reply("SELECT * FROM orders"))
    assert body["status"] == "error"
    assert body["error"]["code"] == "QUERY_TIMEOUT"  # type: ignore[index]
