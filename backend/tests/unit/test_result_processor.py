from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from app.services.result_processor import json_safe, process_rows


def test_json_safe_values() -> None:
    assert json_safe(Decimal("1.50")) == 1.5
    assert json_safe(Decimal("NaN")) is None
    assert json_safe(float("inf")) is None
    assert json_safe(date(2024, 1, 2)) == "2024-01-02"
    assert json_safe(UUID(int=0)) == "00000000-0000-0000-0000-000000000000"
    assert json_safe(b"\x00") == "<binary>"
    assert json_safe({"a": [Decimal(1)]}) == {"a": [1.0]}


def test_column_types() -> None:
    cols, rows = process_rows(
        ["n", "s", "d", "ts", "b", "empty", "mixed"],
        [
            (Decimal(1), "x", date(2024, 1, 1), datetime(2024, 1, 1, 9), True, None, 1),
            (2, None, None, None, False, None, "a"),
        ],
    )
    assert [c.type for c in cols] == [
        "number",
        "string",
        "date",
        "datetime",
        "boolean",
        "unknown",
        "string",
    ]
    assert rows[0][0] == 1.0 and rows[0][3] == "2024-01-01T09:00:00"
