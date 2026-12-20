"""Reads the demo database structure (cached) and serves bounded table samples."""

import time
from datetime import date, datetime
from datetime import time as dtime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Engine, inspect, text
from sqlalchemy.engine.interfaces import ReflectedColumn

from app.core.errors import NotFoundError
from app.models.schemas import (
    ColumnInfo,
    ForeignKeyInfo,
    SampleResult,
    TableDetail,
    TableSummary,
)

_TTL_SECONDS = 300
MAX_SAMPLE = 100


def _json_safe(value: object) -> object:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime | date | dtime | UUID):
        return str(value)
    if isinstance(value, bytes | memoryview):
        return "<binary>"
    return value


class SchemaService:
    def __init__(self, engine: Engine, ttl: float = _TTL_SECONDS) -> None:
        self._engine = engine
        self._ttl = ttl
        self._cache: tuple[float, list[TableDetail], dict[str, int | None]] | None = None

    def _load(self) -> tuple[list[TableDetail], dict[str, int | None]]:
        now = time.monotonic()
        if self._cache and now - self._cache[0] < self._ttl:
            return self._cache[1], self._cache[2]
        insp = inspect(self._engine)
        details: list[TableDetail] = []
        for name in sorted(insp.get_table_names()):
            pk = set(insp.get_pk_constraint(name).get("constrained_columns") or [])
            cols = [self._column(c, pk) for c in insp.get_columns(name)]
            fks = [
                ForeignKeyInfo(column=c, ref_table=fk["referred_table"], ref_column=r)
                for fk in insp.get_foreign_keys(name)
                for c, r in zip(fk["constrained_columns"], fk["referred_columns"], strict=False)
            ]
            idx = [i["name"] for i in insp.get_indexes(name) if i.get("name")]
            comment = insp.get_table_comment(name).get("text")
            details.append(
                TableDetail(name=name, comment=comment, columns=cols, foreign_keys=fks, indexes=idx)
            )
        counts = self._estimated_counts()
        self._cache = (now, details, counts)
        return details, counts

    @staticmethod
    def _column(c: ReflectedColumn, pk: set[str]) -> ColumnInfo:
        return ColumnInfo(
            name=c["name"],
            type=str(c["type"]),
            nullable=bool(c["nullable"]),
            pk=c["name"] in pk,
            comment=c.get("comment"),
        )

    def _estimated_counts(self) -> dict[str, int | None]:
        sql = text(
            "SELECT c.relname, c.reltuples::bigint FROM pg_class c "
            "JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = current_schema() AND c.relkind = 'r'"
        )
        with self._engine.connect() as conn:
            return {r[0]: (r[1] if r[1] >= 0 else None) for r in conn.execute(sql)}

    def invalidate(self) -> None:
        self._cache = None

    def tables(self) -> list[TableSummary]:
        details, counts = self._load()
        schema = inspect(self._engine).default_schema_name or "public"
        return [
            TableSummary(
                name=d.name, schema_name=schema, row_count=counts.get(d.name), comment=d.comment
            )
            for d in details
        ]

    def all_details(self) -> list[TableDetail]:
        return self._load()[0]

    def table(self, name: str) -> TableDetail:
        for d in self._load()[0]:
            if d.name == name:
                return d
        raise NotFoundError(f"Table '{name}' not found")

    def sample(self, name: str, limit: int = 20) -> SampleResult:
        detail = self.table(name)  # whitelist: only inspected names reach the SQL string
        limit = max(1, min(limit, MAX_SAMPLE))
        quoted = self._engine.dialect.identifier_preparer.quote(detail.name)
        with self._engine.connect() as conn:
            result = conn.execute(text(f"SELECT * FROM {quoted} LIMIT :n"), {"n": limit})
            rows = [[_json_safe(v) for v in r] for r in result]
            cols = list(result.keys())
        return SampleResult(columns=cols, rows=rows, row_count=len(rows))
