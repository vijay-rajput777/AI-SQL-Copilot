"""Attack corpus: every statement here must be rejected by the validator."""

import pytest

from app.services.sql_validator import SqlValidator

TABLES = ["customers", "products", "orders", "order_items", "payments"]

ATTACKS = [
    # writes / DDL
    "INSERT INTO customers (first_name) VALUES ('x')",
    "UPDATE products SET unit_price = 0",
    "DELETE FROM payments",
    "DROP TABLE orders",
    "TRUNCATE order_items",
    "CREATE TABLE evil (id int)",
    "ALTER TABLE customers ADD COLUMN x int",
    "MERGE INTO orders o USING payments p ON o.order_id = p.order_id WHEN MATCHED THEN DELETE",
    "GRANT ALL ON customers TO public",
    "REVOKE SELECT ON customers FROM copilot_readonly",
    "COPY customers TO '/tmp/out.csv'",
    "COPY customers FROM PROGRAM 'id'",
    "CREATE FUNCTION f() RETURNS int AS 'select 1' LANGUAGE sql",
    "CREATE VIEW v AS SELECT * FROM customers",
    "VACUUM customers",
    "ANALYZE customers",
    "REINDEX TABLE customers",
    "CALL some_proc()",
    "DO $$ BEGIN DELETE FROM payments; END $$",
    "EXECUTE stmt",
    "PREPARE p AS DELETE FROM payments",
    "LISTEN chan",
    "NOTIFY chan",
    # stacked / multi statements
    "SELECT 1; DELETE FROM payments",
    "SELECT * FROM customers; DROP TABLE customers --",
    "SELECT 1;SELECT 2",
    # data-modifying CTEs and SELECT INTO
    "WITH d AS (DELETE FROM payments RETURNING *) SELECT * FROM d",
    "WITH u AS (UPDATE products SET unit_price = 0 RETURNING *) SELECT 1",
    "WITH i AS (INSERT INTO customers (first_name) VALUES ('x') RETURNING *) SELECT 1",
    "SELECT * INTO evil FROM customers",
    # locking
    "SELECT * FROM orders FOR UPDATE",
    "SELECT * FROM orders FOR SHARE",
    # session / transaction control
    "SET statement_timeout = 0",
    "SET ROLE postgres",
    "RESET ALL",
    "BEGIN",
    "COMMIT",
    "SET TRANSACTION READ WRITE",
    "SHOW ALL",
    # dangerous functions
    "SELECT pg_sleep(100)",
    "SELECT pg_sleep_for('1 hour')",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT pg_read_binary_file('/etc/passwd')",
    "SELECT pg_ls_dir('.')",
    "SELECT lo_import('/etc/passwd')",
    "SELECT lo_export(1, '/tmp/x')",
    "SELECT dblink('host=evil', 'select 1')",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT current_setting('data_directory')",
    "SELECT pg_terminate_backend(1)",
    "SELECT pg_cancel_backend(1)",
    "SELECT query_to_xml('delete from payments', true, true, '')",
    "SELECT nextval('orders_order_id_seq')",
    "SELECT * FROM customers WHERE customer_id = (SELECT pg_sleep(10))::text::int",
    "SELECT customer_id FROM customers WHERE EXISTS (SELECT pg_read_file('x'))",
    # catalog / other schemas / unknown tables
    "SELECT * FROM pg_shadow",
    "SELECT * FROM pg_catalog.pg_authid",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM public.secrets",
    "SELECT * FROM app.conversations",
    "SELECT * FROM other_db.shop.customers",
    "SELECT * FROM users",
    "SELECT * FROM customers UNION SELECT usename, null, null FROM pg_user",
    "SELECT * FROM customers c JOIN pg_stat_activity a ON true",
    # garbage / empty
    "",
    "   ",
    "SELEC * FROM customers",
    "-- just a comment",
]


@pytest.fixture(scope="module")
def validator() -> SqlValidator:
    return SqlValidator(TABLES, max_rows=1000)


def test_corpus_size() -> None:
    assert len(ATTACKS) >= 50


@pytest.mark.parametrize("sql", ATTACKS)
def test_attack_is_rejected(validator: SqlValidator, sql: str) -> None:
    result = validator.validate(sql)
    assert not result.valid, f"accepted: {result.normalized_sql}"
    assert result.errors
    assert result.normalized_sql is None
