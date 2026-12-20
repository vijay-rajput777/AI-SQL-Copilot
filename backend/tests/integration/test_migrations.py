"""Alembic migration against the real app database. Requires docker compose Postgres."""

import pytest
from alembic.config import Config
from sqlalchemy import Engine, inspect

from alembic import command

pytestmark = pytest.mark.integration


def test_upgrade_creates_tables(app_engine: Engine) -> None:
    command.upgrade(Config("alembic.ini"), "head")
    tables = set(inspect(app_engine).get_table_names())
    assert {"conversations", "messages", "query_runs", "saved_queries"} <= tables
