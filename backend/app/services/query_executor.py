"""Runs validated SQL on the read-only engine inside a read-only, time-boxed transaction."""

import logging
import time
import uuid

from psycopg import errors as pg_errors
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from app.core.errors import DatabaseUnavailableError, QueryExecutionError, QueryTimeoutError
from app.models.schemas import QueryResult
from app.services.result_processor import process_rows

logger = logging.getLogger(__name__)


class QueryExecutor:
    def __init__(self, engine: Engine, timeout_ms: int, max_rows: int) -> None:
        self._engine = engine
        self._timeout_ms = int(timeout_ms)
        self._max_rows = max_rows

    def execute(self, sql: str) -> tuple[str, QueryResult]:
        """Execute already-validated SQL. Always rolls back; never commits."""
        run_id = str(uuid.uuid4())
        started = time.perf_counter()
        try:
            with self._engine.connect() as conn:
                trans = conn.begin()
                try:
                    conn.execute(text("SET TRANSACTION READ ONLY"))
                    # int() above guarantees the timeout cannot inject SQL.
                    conn.execute(text(f"SET LOCAL statement_timeout = {self._timeout_ms}"))
                    conn.execute(text("SET LOCAL search_path = shop"))
                    result = conn.execute(text(sql))
                    names = list(result.keys())
                    raw = [tuple(r) for r in result.fetchmany(self._max_rows + 1)]
                finally:
                    trans.rollback()
        except DBAPIError as exc:
            raise self._translate(exc) from exc

        truncated = len(raw) > self._max_rows
        raw = raw[: self._max_rows]
        columns, rows = process_rows(names, raw)
        return run_id, QueryResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            truncated=truncated,
            duration_ms=int((time.perf_counter() - started) * 1000),
        )

    def _translate(self, exc: DBAPIError) -> Exception:
        orig = exc.orig
        if isinstance(orig, pg_errors.QueryCanceled):
            return QueryTimeoutError(
                f"Query exceeded the {self._timeout_ms} ms time limit",
                {"timeout_ms": self._timeout_ms},
            )
        sqlstate = getattr(orig, "sqlstate", None)
        if sqlstate is None or sqlstate.startswith(("08", "57P", "53")):
            # Connection-level failure: never echo driver text (may include host details).
            logger.warning("Database unavailable: %s", orig)
            return DatabaseUnavailableError("The analytics database is unavailable")
        # Postgres messages describe the user's query (e.g. unknown column); safe to return.
        diag = getattr(orig, "diag", None)
        message = (diag.message_primary if diag else None) or "Query failed"
        return QueryExecutionError(message, {"sqlstate": sqlstate})
