"""FastAPI dependency providers. Tests override these via ``app.dependency_overrides``."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.ai.base import LlmProvider
from app.ai.registry import build_provider
from app.core.config import Settings, get_settings
from app.db.engines import get_app_engine, get_readonly_engine, ping
from app.services.history_service import HistoryService
from app.services.query_executor import QueryExecutor
from app.services.schema_service import SchemaService
from app.services.sql_validator import SqlValidator

SettingsDep = Annotated[Settings, Depends(get_settings)]
ReadonlyEngineDep = Annotated[Engine, Depends(get_readonly_engine)]
AppEngineDep = Annotated[Engine, Depends(get_app_engine)]


def get_db_pinger() -> Callable[[Engine], bool]:
    return ping


PingerDep = Annotated[Callable[[Engine], bool], Depends(get_db_pinger)]


_schema_service: SchemaService | None = None


def get_schema_service(engine: ReadonlyEngineDep) -> SchemaService:
    global _schema_service
    if _schema_service is None or _schema_service._engine is not engine:
        _schema_service = SchemaService(engine)
    return _schema_service


SchemaServiceDep = Annotated[SchemaService, Depends(get_schema_service)]

ProviderFactory = Callable[[Settings, str | None, str | None], LlmProvider]


def get_provider_factory() -> ProviderFactory:
    return build_provider


ProviderFactoryDep = Annotated[ProviderFactory, Depends(get_provider_factory)]


def get_sql_validator(schema: SchemaServiceDep, settings: SettingsDep) -> SqlValidator:
    return SqlValidator((t.name for t in schema.all_details()), settings.max_result_rows)


SqlValidatorDep = Annotated[SqlValidator, Depends(get_sql_validator)]


def get_query_executor(engine: ReadonlyEngineDep, settings: SettingsDep) -> QueryExecutor:
    return QueryExecutor(engine, settings.query_timeout_ms, settings.max_result_rows)


QueryExecutorDep = Annotated[QueryExecutor, Depends(get_query_executor)]


_history_service: HistoryService | None = None


def get_history_service(engine: AppEngineDep) -> HistoryService:
    global _history_service
    if _history_service is None:
        _history_service = HistoryService(lambda: Session(engine, expire_on_commit=False))
    return _history_service


HistoryDep = Annotated[HistoryService, Depends(get_history_service)]
