"""AST-based SQL validation (SQLGlot, postgres dialect).

The validator is the gatekeeper for every statement that reaches the read-only engine.
It accepts a single SELECT-shaped statement over known tables, rejects writes, DDL,
side-effecting functions and locking clauses, clamps the outer LIMIT, and returns the
regenerated SQL: what runs is exactly what was validated.
"""

from collections.abc import Iterable

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from app.models.schemas import ValidationResult

MAX_SQL_LENGTH = 20_000

_QUERY_ROOTS: tuple[type[exp.Expression], ...] = (exp.Select, exp.SetOperation)

_FORBIDDEN_NODES: tuple[type[exp.Expression], ...] = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Merge,
    exp.Create,
    exp.Drop,
    exp.Alter,
    exp.Command,
    exp.Copy,
    exp.Grant,
    exp.Transaction,
    exp.Commit,
    exp.Rollback,
    exp.Set,
    exp.Into,
    exp.Lock,
    exp.TruncateTable,
    exp.Use,
    exp.Pragma,
)

_FORBIDDEN_FUNCTIONS = frozenset(
    {
        "set_config",
        "current_setting",
        "query_to_xml",
        "query_to_xml_and_xmlschema",
        "table_to_xml",
        "database_to_xml",
        "schema_to_xml",
        "cursor_to_xml",
        "xpath",
        "txid_current",
        "nextval",
        "setval",
        "currval",
        "lastval",
        "version",
        "inet_server_addr",
        "inet_server_port",
        "inet_client_addr",
    }
)
_FORBIDDEN_PREFIXES = ("pg_", "lo_", "dblink", "file_")


def _function_name(node: exp.Func) -> str:
    if isinstance(node, exp.Anonymous):
        return str(node.this).lower()
    return node.sql_name().lower()


class SqlValidator:
    def __init__(
        self,
        allowed_tables: Iterable[str],
        max_rows: int,
        allowed_schemas: Iterable[str] = ("shop",),
    ) -> None:
        self._tables = {t.lower() for t in allowed_tables}
        self._schemas = {s.lower() for s in allowed_schemas}
        self._max_rows = max_rows

    def validate(self, sql: str, max_rows: int | None = None) -> ValidationResult:
        errors = self._errors(sql, min(max_rows or self._max_rows, self._max_rows))
        if isinstance(errors, list):
            return ValidationResult(valid=False, errors=errors, normalized_sql=None)
        return ValidationResult(valid=True, errors=[], normalized_sql=errors)

    def _errors(self, sql: str, max_rows: int) -> list[str] | str:
        """Return a list of errors, or the normalized SQL when valid."""
        if not sql.strip():
            return ["SQL is empty"]
        if len(sql) > MAX_SQL_LENGTH:
            return [f"SQL is longer than {MAX_SQL_LENGTH} characters"]
        try:
            statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
        except ParseError as exc:
            return [f"Could not parse SQL: {exc.errors[0]['description'] if exc.errors else exc}"]
        if len(statements) != 1:
            return ["Exactly one SQL statement is allowed"]
        tree = statements[0]

        if not isinstance(tree, _QUERY_ROOTS):
            return ["Only SELECT queries are allowed"]

        errors: list[str] = []
        cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE)}
        for node in tree.walk():
            if isinstance(node, _FORBIDDEN_NODES):
                errors.append(f"Statement type '{node.key.upper()}' is not allowed")
            elif isinstance(node, exp.Select) and node.args.get("locks"):
                errors.append("Row-locking clauses (FOR UPDATE/SHARE) are not allowed")
            elif isinstance(node, exp.Func):
                name = _function_name(node)
                if name in _FORBIDDEN_FUNCTIONS or name.startswith(_FORBIDDEN_PREFIXES):
                    errors.append(f"Function '{name}' is not allowed")
            elif isinstance(node, exp.Table):
                errors.extend(self._table_errors(node, cte_names))
        if errors:
            return sorted(set(errors))

        self._clamp_limit(tree, max_rows)
        return tree.sql(dialect="postgres")

    def _table_errors(self, table: exp.Table, cte_names: set[str]) -> list[str]:
        name = table.name.lower()
        if not name:  # table-valued function, e.g. generate_series(...) AS t
            return [] if isinstance(table.this, exp.Func) else ["Unsupported FROM source"]
        if table.args.get("catalog"):
            return [f"Cross-database reference '{table.sql()}' is not allowed"]
        schema = table.db.lower()
        if not schema and name in cte_names:
            return []
        if schema and schema not in self._schemas:
            return [f"Schema '{schema}' is not allowed"]
        if name not in self._tables:
            return [f"Unknown table '{name}'"]
        return []

    def _clamp_limit(self, tree: exp.Expression, max_rows: int) -> None:
        limit = tree.args.get("limit")
        current: int | None = None
        if isinstance(limit, exp.Limit):
            value = limit.expression
            if isinstance(value, exp.Literal) and value.is_int:
                current = int(value.this)
        if current is None or current > max_rows:
            tree.set("limit", exp.Limit(expression=exp.Literal.number(max_rows)))
