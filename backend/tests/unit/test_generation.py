import json

import pytest
from fastapi.testclient import TestClient

from app.ai.fake_provider import FakeProvider
from app.api.deps import get_provider_factory, get_schema_service
from app.core.errors import LlmOutputInvalidError
from app.models.schemas import ColumnInfo, ForeignKeyInfo, TableDetail
from app.prompts.builder import format_schema, parse_llm_output, select_relevant
from app.services.sql_generation import generate_sql

GOOD = json.dumps(
    {
        "sql": "SELECT 1",
        "explanation": "e",
        "tables_used": ["t"],
        "assumptions": [],
        "confidence": 0.9,
    }
)


def _table(name: str, cols: list[str], fks: list[ForeignKeyInfo] | None = None) -> TableDetail:
    return TableDetail(
        name=name,
        comment=None,
        columns=[
            ColumnInfo(name=c, type="TEXT", nullable=True, pk=c == "id", comment=None) for c in cols
        ],
        foreign_keys=fks or [],
        indexes=[],
    )


class StubSchema:
    def __init__(self, tables: list[TableDetail]) -> None:
        self._t = tables

    def all_details(self) -> list[TableDetail]:
        return self._t


def test_parse_plain_json() -> None:
    assert parse_llm_output(GOOD).sql == "SELECT 1"


def test_parse_strips_markdown_fence() -> None:
    assert parse_llm_output(f"```json\n{GOOD}\n```").confidence == 0.9


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "no json here",
        "{not json}",
        '{"explanation": "missing sql"}',
        '{"sql": "x", "confidence": 5}',
    ],
)
def test_parse_rejects_malformed(raw: str) -> None:
    with pytest.raises(LlmOutputInvalidError):
        parse_llm_output(raw)


def test_generate_retries_after_malformed_output() -> None:
    provider = FakeProvider(["garbage", GOOD])
    out = generate_sql("how many?", StubSchema([_table("t", ["id"])]), provider, 100)  # type: ignore[arg-type]
    assert out.sql == "SELECT 1"
    assert len(provider.calls) == 2
    assert "invalid" in provider.calls[1][1]


def test_generate_gives_up_after_two_bad_replies() -> None:
    provider = FakeProvider(["garbage"])
    with pytest.raises(LlmOutputInvalidError):
        generate_sql("how many?", StubSchema([_table("t", ["id"])]), provider, 100)  # type: ignore[arg-type]
    assert len(provider.calls) == 2


def test_schema_formatting_includes_fk() -> None:
    fk = ForeignKeyInfo(column="cid", ref_table="customers", ref_column="id")
    text = format_schema([_table("orders", ["id", "cid"], [fk])])
    assert "orders(id TEXT PK, cid TEXT)" in text
    assert "FK orders.cid -> customers.id" in text


def test_relevance_selection_for_large_schemas() -> None:
    tables = [_table(f"t{i}", ["id"]) for i in range(30)]
    tables.append(_table("customers", ["id", "name"]))
    picked = select_relevant("list customers", tables)
    assert [t.name for t in picked] == ["customers"]


def test_generate_endpoint(client: TestClient) -> None:
    provider = FakeProvider([GOOD])
    client.app.dependency_overrides[get_provider_factory] = lambda: lambda *_: provider  # type: ignore[attr-defined]
    client.app.dependency_overrides[get_schema_service] = lambda: StubSchema([_table("t", ["id"])])  # type: ignore[attr-defined]
    resp = client.post("/api/v1/queries/generate", json={"question": "count things"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["sql"] == "SELECT 1" and body["provider"] == "fake"


def test_generate_endpoint_bad_output_is_502(client: TestClient) -> None:
    client.app.dependency_overrides[get_provider_factory] = lambda: lambda *_: FakeProvider(["x"])  # type: ignore[attr-defined]
    client.app.dependency_overrides[get_schema_service] = lambda: StubSchema([])  # type: ignore[attr-defined]
    resp = client.post("/api/v1/queries/generate", json={"question": "count things"})
    assert resp.status_code == 502
    assert resp.json()["error"]["code"] == "LLM_OUTPUT_INVALID"


def test_generate_unconfigured_provider_is_400(client: TestClient) -> None:
    client.app.dependency_overrides.clear()  # type: ignore[attr-defined]
    client.app.dependency_overrides[get_schema_service] = lambda: StubSchema([])  # type: ignore[attr-defined]
    resp = client.post("/api/v1/queries/generate", json={"question": "x y z", "provider": "gemini"})
    assert resp.status_code == 400
