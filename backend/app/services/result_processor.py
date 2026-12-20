"""Turns raw DB rows into JSON-safe values with a coarse column type per column."""

from collections.abc import Sequence
from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID

from app.models.schemas import ResultColumn


def json_safe(value: object) -> object:
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, float):
        return value if value == value and abs(value) != float("inf") else None
    if isinstance(value, Decimal):
        return float(value) if value.is_finite() else None
    if isinstance(value, datetime | date | time):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, bytes | bytearray | memoryview):
        return "<binary>"
    if isinstance(value, list | tuple):
        return [json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    return str(value)


def _type_of(value: object) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int | float | Decimal):
        return "number"
    if isinstance(value, datetime):
        return "datetime"
    if isinstance(value, date):
        return "date"
    if isinstance(value, time):
        return "time"
    if isinstance(value, dict | list):
        return "json"
    return "string"


def infer_columns(names: Sequence[str], rows: Sequence[Sequence[object]]) -> list[ResultColumn]:
    columns: list[ResultColumn] = []
    for i, name in enumerate(names):
        kinds = {_type_of(r[i]) for r in rows if r[i] is not None}
        kind = kinds.pop() if len(kinds) == 1 else ("string" if kinds else "unknown")
        columns.append(ResultColumn(name=name, type=kind))
    return columns


def process_rows(
    names: Sequence[str], raw: Sequence[Sequence[object]]
) -> tuple[list[ResultColumn], list[list[object]]]:
    return infer_columns(names, raw), [[json_safe(v) for v in r] for r in raw]
