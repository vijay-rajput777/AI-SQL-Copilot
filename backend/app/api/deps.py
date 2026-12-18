"""FastAPI dependency providers. Tests override these via ``app.dependency_overrides``."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine

from app.core.config import Settings, get_settings
from app.db.engines import get_app_engine, get_readonly_engine, ping

SettingsDep = Annotated[Settings, Depends(get_settings)]
ReadonlyEngineDep = Annotated[Engine, Depends(get_readonly_engine)]
AppEngineDep = Annotated[Engine, Depends(get_app_engine)]


def get_db_pinger() -> Callable[[Engine], bool]:
    return ping


PingerDep = Annotated[Callable[[Engine], bool], Depends(get_db_pinger)]
