import os

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError

from app.core.config import Settings, get_settings

# Unit tests must import the app without a real environment (e.g. in CI's unit job).
try:
    Settings()
except ValidationError:
    os.environ.setdefault("DEMO_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/none")
    os.environ.setdefault("APP_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/none")
    get_settings.cache_clear()


@pytest.fixture
def client() -> TestClient:
    from app.main import create_app

    return TestClient(create_app())


def _engine_or_skip(url: str) -> Engine:
    engine = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError:
        pytest.skip("Postgres not reachable; run `docker compose up -d postgres`")
    return engine


@pytest.fixture(scope="session")
def readonly_engine() -> Engine:
    return _engine_or_skip(get_settings().demo_database_url.get_secret_value())


@pytest.fixture(scope="session")
def app_engine() -> Engine:
    return _engine_or_skip(get_settings().app_database_url.get_secret_value())
