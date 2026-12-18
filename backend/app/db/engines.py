"""SQLAlchemy engines. Two separate connection pools with two separate roles:

* ``readonly`` - the demo data, SELECT-only role. All user/AI SQL runs here.
* ``app``      - application state (history, conversations).
"""

from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings


@lru_cache
def get_readonly_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.demo_database_url.get_secret_value(),
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 5},
    )


@lru_cache
def get_app_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.app_database_url.get_secret_value(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


def ping(engine: Engine) -> bool:
    """Return True if the database answers a trivial query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
