"""Conversation context, history, saved queries and stats (SQLite-backed, fake provider)."""

import json

import pytest
from fastapi.testclient import TestClient

from app.ai.fake_provider import FakeProvider
from app.api.deps import (
    get_provider_factory,
    get_query_executor,
    get_schema_service,
    get_sql_validator,
)
from app.models.schemas import QueryResult, ResultColumn
from app.services.history_service import HistoryService
from app.services.sql_validator import SqlValidator

API = "/api/v1"


def _reply(sql: str) -> str:
    return json.dumps({"sql": sql, "explanation": f"explains {sql}", "confidence": 0.9})


class _Schema:
    def all_details(self) -> list[object]:
        return []


class _Executor:
    def execute(self, sql: str, *_: object) -> tuple[str, QueryResult]:
        return "r", QueryResult(
            columns=[ResultColumn(name="n", type="number")],
            rows=[[1]],
            row_count=1,
            truncated=False,
            duration_ms=7,
        )


@pytest.fixture
def provider(client: TestClient) -> FakeProvider:
    p = FakeProvider([_reply("SELECT 1 FROM orders")])
    o = client.app.dependency_overrides  # type: ignore[attr-defined]
    o[get_provider_factory] = lambda: lambda *_: p
    o[get_schema_service] = lambda: _Schema()
    o[get_sql_validator] = lambda: SqlValidator(["orders"], 100)
    o[get_query_executor] = lambda: _Executor()
    return p


def _ask(
    client: TestClient, question: str, conversation_id: str | None = None
) -> dict[str, object]:
    resp = client.post(
        f"{API}/queries/ask", json={"question": question, "conversation_id": conversation_id}
    )
    assert resp.status_code == 200, resp.text
    return resp.json()  # type: ignore[no-any-return]


def test_follow_up_prompt_contains_earlier_turn(client: TestClient, provider: FakeProvider) -> None:
    first = _ask(client, "orders per month")
    conv = str(first["conversation_id"])
    _ask(client, "now only for 2024", conv)
    _, user_prompt = provider.calls[-1]
    assert "orders per month" in user_prompt
    assert "SELECT 1 FROM orders" in user_prompt
    assert "now only for 2024" in user_prompt


def test_first_question_has_no_context(client: TestClient, provider: FakeProvider) -> None:
    _ask(client, "orders per month")
    assert "Earlier in this conversation" not in provider.calls[0][1]


def test_conversation_persists_messages(client: TestClient, provider: FakeProvider) -> None:
    conv = str(_ask(client, "orders per month")["conversation_id"])
    _ask(client, "and per year", conv)
    detail = client.get(f"{API}/conversations/{conv}").json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant", "user", "assistant"]
    listing = client.get(f"{API}/conversations").json()
    assert listing["total"] == 1 and listing["items"][0]["message_count"] == 4


def test_unknown_conversation_is_404(client: TestClient, provider: FakeProvider) -> None:
    resp = client.post(
        f"{API}/queries/generate",
        json={"question": "orders?", "conversation_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert resp.status_code == 404
    assert client.get(f"{API}/conversations/not-a-uuid").status_code == 404


def test_delete_conversation(client: TestClient, provider: FakeProvider) -> None:
    conv = str(_ask(client, "orders per month")["conversation_id"])
    assert client.delete(f"{API}/conversations/{conv}").status_code == 204
    assert client.get(f"{API}/conversations/{conv}").status_code == 404


def test_history_records_runs_and_filters(client: TestClient, provider: FakeProvider) -> None:
    _ask(client, "orders per month")
    client.post(f"{API}/queries/execute", json={"sql": "DELETE FROM orders"})
    everything = client.get(f"{API}/history").json()
    assert everything["total"] == 2
    ok = client.get(f"{API}/history", params={"status": "success"}).json()
    assert ok["total"] == 1 and ok["items"][0]["row_count"] == 1
    bad = client.get(f"{API}/history", params={"status": "validation_error"}).json()
    assert bad["total"] == 1 and bad["items"][0]["error_code"] == "SQL_INVALID"
    found = client.get(f"{API}/history", params={"q": "PER MONTH"}).json()
    assert found["total"] == 1


def test_saved_query_crud(client: TestClient) -> None:
    created = client.post(f"{API}/saved-queries", json={"name": "Top", "sql": "SELECT 1"})
    assert created.status_code == 201
    sid = created.json()["id"]
    assert (
        client.patch(f"{API}/saved-queries/{sid}", json={"name": "Best"}).json()["name"] == "Best"
    )
    assert len(client.get(f"{API}/saved-queries").json()) == 1
    assert client.delete(f"{API}/saved-queries/{sid}").status_code == 204
    assert client.get(f"{API}/saved-queries").json() == []
    assert client.delete(f"{API}/saved-queries/{sid}").status_code == 404


def test_saved_query_validation(client: TestClient) -> None:
    assert client.post(f"{API}/saved-queries", json={"name": "", "sql": "x"}).status_code == 422


def test_stats(client: TestClient, provider: FakeProvider) -> None:
    _ask(client, "orders per month")
    client.post(f"{API}/queries/execute", json={"sql": "DROP TABLE orders"})
    s = client.get(f"{API}/stats").json()
    assert s["total_runs"] == 2 and s["success_runs"] == 1 and s["success_rate"] == 0.5
    assert s["conversations"] == 1 and s["by_provider"] == [{"provider": "fake", "runs": 1}]


def test_history_survives_a_new_service_instance(history_service: HistoryService) -> None:
    cid = history_service.start_or_continue(None, "hello")
    history_service.add_exchange(cid, "hello", "SELECT 1", "e")
    assert history_service.recent_turns(cid) == [("hello", "SELECT 1")]
