"""Checks the seeded demo database and the read-only role's privileges.

Requires `docker compose up -d postgres`; skipped otherwise.
"""

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.integration


def _scalar(engine: Engine, sql: str) -> object:
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


@pytest.mark.parametrize(
    ("table", "minimum"),
    [
        ("customers", 2000),
        ("products", 200),
        ("orders", 15000),
        ("order_items", 30000),
        ("payments", 14000),
    ],
)
def test_seed_volumes(readonly_engine: Engine, table: str, minimum: int) -> None:
    count = _scalar(readonly_engine, f"SELECT count(*) FROM shop.{table}")
    assert isinstance(count, int) and count >= minimum


def test_order_totals_match_line_items(readonly_engine: Engine) -> None:
    mismatches = _scalar(
        readonly_engine,
        """
        SELECT count(*) FROM shop.orders o
        JOIN (SELECT order_id, sum(quantity * unit_price * (1 - discount)) AS items
              FROM shop.order_items GROUP BY order_id) i USING (order_id)
        WHERE abs(o.total_amount - (i.items + o.shipping_cost)) > 0.01
        """,
    )
    assert mismatches == 0


def test_every_order_has_items(readonly_engine: Engine) -> None:
    orphans = _scalar(
        readonly_engine,
        "SELECT count(*) FROM shop.orders o "
        "WHERE NOT EXISTS (SELECT 1 FROM shop.order_items i WHERE i.order_id = o.order_id)",
    )
    assert orphans == 0


def test_search_path_defaults_to_shop(readonly_engine: Engine) -> None:
    assert _scalar(readonly_engine, "SELECT count(*) > 0 FROM customers") is True


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO shop.customers (first_name, last_name, email, city, state, country, segment,"
        " created_at) VALUES ('x','y','x@y.z','c','s','c','consumer', now())",
        "UPDATE shop.products SET unit_price = 0",
        "DELETE FROM shop.payments",
        "DROP TABLE shop.orders",
        "CREATE TABLE shop.evil (id int)",
        "CREATE TABLE public.evil (id int)",
        "TRUNCATE shop.order_items",
    ],
)
def test_readonly_role_cannot_write(readonly_engine: Engine, statement: str) -> None:
    with readonly_engine.connect() as conn, pytest.raises(DBAPIError):
        conn.execute(text(statement))


def test_readonly_role_cannot_escape_read_only_transaction(readonly_engine: Engine) -> None:
    # The role defaults to read-only transactions, but a client could ask for read-write;
    # privileges must still block the write.
    with readonly_engine.connect() as conn, pytest.raises(DBAPIError):
        conn.execute(text("SET TRANSACTION READ WRITE"))
        conn.execute(text("DELETE FROM shop.payments"))


def test_readonly_role_has_statement_timeout(readonly_engine: Engine) -> None:
    assert _scalar(readonly_engine, "SHOW statement_timeout") == "10s"


def test_readonly_role_cannot_read_server_files(readonly_engine: Engine) -> None:
    with readonly_engine.connect() as conn, pytest.raises(DBAPIError):
        conn.execute(text("SELECT pg_read_file('/etc/passwd')"))


def test_app_role_cannot_read_demo_data(app_engine: Engine) -> None:
    # Separation of duties: the app role has no access to the analytics database.
    url = app_engine.url.set(database="demo")
    from sqlalchemy import create_engine

    with pytest.raises(DBAPIError):
        create_engine(url).connect().close()
