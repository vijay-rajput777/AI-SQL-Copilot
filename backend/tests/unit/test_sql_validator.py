import pytest

from app.services.sql_validator import SqlValidator

V = SqlValidator(["customers", "orders", "order_items"], max_rows=100)


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM customers",
        "SELECT c.first_name, count(*) FROM customers c JOIN orders o "
        "ON o.customer_id = c.customer_id GROUP BY 1 ORDER BY 2 DESC",
        "SELECT * FROM shop.orders",
        "WITH t AS (SELECT customer_id FROM orders) SELECT * FROM t",
        "SELECT customer_id FROM customers UNION SELECT customer_id FROM orders",
        "SELECT date_trunc('month', order_date), sum(total_amount) FROM orders GROUP BY 1",
        "SELECT * FROM generate_series(1, 3) AS g(n)",
        "SELECT 1",
        "select * from customers;",
    ],
)
def test_accepts_read_queries(sql: str) -> None:
    result = V.validate(sql)
    assert result.valid, result.errors
    assert result.normalized_sql


def test_adds_limit_when_missing() -> None:
    assert (
        V.validate("SELECT * FROM customers").normalized_sql == "SELECT * FROM customers LIMIT 100"
    )


def test_clamps_large_limit() -> None:
    assert V.validate("SELECT * FROM orders LIMIT 5000").normalized_sql.endswith("LIMIT 100")  # type: ignore[union-attr]


def test_keeps_small_limit() -> None:
    assert V.validate("SELECT * FROM orders LIMIT 5").normalized_sql.endswith("LIMIT 5")  # type: ignore[union-attr]


def test_limit_applies_to_whole_union() -> None:
    out = V.validate("SELECT 1 UNION ALL SELECT 2").normalized_sql
    assert out == "SELECT 1 UNION ALL SELECT 2 LIMIT 100"


def test_cte_name_shadowing_is_not_a_bypass() -> None:
    # A CTE may be named like a real table; that is fine, it only reads allowed data.
    assert V.validate("WITH orders AS (SELECT 1 AS x) SELECT * FROM orders").valid
    # But a schema-qualified name never resolves to a CTE.
    assert not V.validate("WITH pg_user AS (SELECT 1) SELECT * FROM pg_catalog.pg_user").valid


def test_error_messages_are_specific() -> None:
    assert V.validate("SELECT * FROM users").errors == ["Unknown table 'users'"]
    assert V.validate("SELECT pg_sleep(1)").errors == ["Function 'pg_sleep' is not allowed"]
