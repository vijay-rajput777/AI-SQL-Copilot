"""QueryExecutor against the real read-only role. Requires docker compose Postgres."""

import pytest
from sqlalchemy import Engine

from app.core.errors import QueryExecutionError, QueryTimeoutError
from app.services.query_executor import QueryExecutor
from app.services.sql_validator import SqlValidator

pytestmark = pytest.mark.integration


def test_executes_and_truncates(readonly_engine: Engine) -> None:
    _, result = QueryExecutor(readonly_engine, 5_000, max_rows=10).execute(
        "SELECT customer_id, email FROM customers"
    )
    assert result.row_count == 10 and result.truncated
    assert [c.type for c in result.columns] == ["number", "string"]


def test_aggregates_are_json_safe(readonly_engine: Engine) -> None:
    _, result = QueryExecutor(readonly_engine, 5_000, 100).execute(
        "SELECT date_trunc('month', order_date) AS m, sum(total_amount) AS s "
        "FROM orders GROUP BY 1 ORDER BY 1"
    )
    assert result.columns[1].type == "number" and isinstance(result.rows[0][1], float)


def test_timeout(readonly_engine: Engine) -> None:
    # Bypasses the validator on purpose to prove the execution layer enforces the timeout.
    with pytest.raises(QueryTimeoutError):
        QueryExecutor(readonly_engine, 200, 10).execute("SELECT pg_sleep(3)")


def test_write_blocked_even_without_validator(readonly_engine: Engine) -> None:
    with pytest.raises(QueryExecutionError):
        QueryExecutor(readonly_engine, 5_000, 10).execute("DELETE FROM payments")


def test_bad_column_message(readonly_engine: Engine) -> None:
    with pytest.raises(QueryExecutionError, match="nope"):
        QueryExecutor(readonly_engine, 5_000, 10).execute("SELECT nope FROM customers")


def test_validator_accepts_real_schema_queries(readonly_engine: Engine) -> None:
    from app.services.schema_service import SchemaService

    names = [t.name for t in SchemaService(readonly_engine).all_details()]
    v = SqlValidator(names, 100)
    sql = v.validate(
        "SELECT c.segment, count(*) FROM customers c JOIN orders o USING (customer_id) GROUP BY 1"
    ).normalized_sql
    assert sql
    _, result = QueryExecutor(readonly_engine, 5_000, 100).execute(sql)
    assert result.row_count > 0
