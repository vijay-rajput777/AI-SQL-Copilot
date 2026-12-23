import logging

from fastapi import APIRouter
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import (
    HistoryDep,
    ProviderFactoryDep,
    QueryExecutorDep,
    SchemaServiceDep,
    SettingsDep,
    SqlValidatorDep,
)
from app.core.errors import AppError, SqlValidationError
from app.models.schemas import (
    AskResponse,
    ExecuteRequest,
    ExecuteResponse,
    GenerateRequest,
    GenerateResponse,
    ValidateRequest,
    ValidationResult,
)
from app.services.chart_recommender import recommend_chart
from app.services.history_service import HistoryService
from app.services.sql_generation import generate_sql

router = APIRouter(prefix="/queries", tags=["queries"])
logger = logging.getLogger(__name__)


def _generate(
    body: GenerateRequest,
    settings: SettingsDep,
    schema: SchemaServiceDep,
    make_provider: ProviderFactoryDep,
    history: HistoryService,
) -> GenerateResponse:
    """Generate SQL with conversation context, and store the exchange (best effort)."""
    provider = make_provider(settings, body.provider, body.model)
    conversation_id: str | None = None
    turns: list[tuple[str, str]] = []
    try:
        conversation_id = history.start_or_continue(body.conversation_id, body.question)
        turns = history.recent_turns(conversation_id)
    except SQLAlchemyError:
        # History is optional: with the app database down, generation still works.
        logger.exception("Conversation store unavailable")
    max_rows = min(body.max_rows or settings.max_result_rows, settings.max_result_rows)
    out = generate_sql(body.question, schema, provider, max_rows, turns)
    if conversation_id:
        out.conversation_id = conversation_id
        try:
            out.message_id = history.add_exchange(
                conversation_id, body.question, out.sql, out.explanation
            )
        except SQLAlchemyError:
            logger.exception("Could not store conversation messages")
    return out


@router.post("/generate", response_model=GenerateResponse)
def generate(
    body: GenerateRequest,
    settings: SettingsDep,
    schema: SchemaServiceDep,
    make_provider: ProviderFactoryDep,
    history: HistoryDep,
) -> GenerateResponse:
    return _generate(body, settings, schema, make_provider, history)


@router.post("/validate", response_model=ValidationResult)
def validate(body: ValidateRequest, validator: SqlValidatorDep) -> ValidationResult:
    return validator.validate(body.sql, body.max_rows)


@router.post("/execute", response_model=ExecuteResponse)
def execute(
    body: ExecuteRequest,
    validator: SqlValidatorDep,
    executor: QueryExecutorDep,
    history: HistoryDep,
) -> ExecuteResponse:
    # Always re-validate: the SQL may have been edited by the user since generation.
    check = validator.validate(body.sql, body.max_rows)
    if not check.valid or check.normalized_sql is None:
        history.record_run(
            sql=body.sql,
            status="validation_error",
            conversation_id=body.conversation_id,
            error_code=SqlValidationError.code,
            error_message="; ".join(check.errors),
        )
        raise SqlValidationError("SQL failed validation", {"errors": check.errors})
    try:
        run_id, result = executor.execute(check.normalized_sql, body.timeout_ms, body.max_rows)
    except AppError as exc:
        history.record_run(
            sql=check.normalized_sql,
            status="timeout" if exc.code == "QUERY_TIMEOUT" else "db_error",
            conversation_id=body.conversation_id,
            error_code=exc.code,
            error_message=exc.message,
        )
        raise
    saved_id = history.record_run(
        sql=check.normalized_sql,
        status="success",
        conversation_id=body.conversation_id,
        row_count=result.row_count,
        duration_ms=result.duration_ms,
    )
    return ExecuteResponse(
        run_id=saved_id or run_id,
        sql=check.normalized_sql,
        result=result,
        chart=recommend_chart(result),
    )


@router.post("/ask", response_model=AskResponse)
def ask(
    body: GenerateRequest,
    settings: SettingsDep,
    schema: SchemaServiceDep,
    make_provider: ProviderFactoryDep,
    validator: SqlValidatorDep,
    executor: QueryExecutorDep,
    history: HistoryDep,
) -> AskResponse:
    generated = _generate(body, settings, schema, make_provider, history)
    check = validator.validate(generated.sql, body.max_rows)
    base = generated.model_dump()

    def record(
        status: str,
        error_code: str | None = None,
        error_message: str | None = None,
        row_count: int | None = None,
        duration_ms: int | None = None,
    ) -> str | None:
        return history.record_run(
            sql=check.normalized_sql or generated.sql,
            question=body.question,
            conversation_id=generated.conversation_id,
            provider=generated.provider,
            model=generated.model,
            llm_latency_ms=generated.llm_latency_ms,
            status=status,
            error_code=error_code,
            error_message=error_message,
            row_count=row_count,
            duration_ms=duration_ms,
        )

    if not check.valid or check.normalized_sql is None:
        record(
            "validation_error",
            error_code=SqlValidationError.code,
            error_message="; ".join(check.errors),
        )
        error = {"code": SqlValidationError.code, "message": "Generated SQL failed validation"}
        return AskResponse(**base, status="invalid", validation=check, error=error)
    try:
        run_id, result = executor.execute(check.normalized_sql, body.timeout_ms, body.max_rows)
    except AppError as exc:
        record(
            "timeout" if exc.code == "QUERY_TIMEOUT" else "db_error",
            error_code=exc.code,
            error_message=exc.message,
        )
        return AskResponse(
            **base,
            status="error",
            validation=check,
            error={"code": exc.code, "message": exc.message, "details": exc.details},
        )
    saved_id = record("success", row_count=result.row_count, duration_ms=result.duration_ms)
    return AskResponse(
        **base,
        status="ok",
        validation=check,
        run_id=saved_id or run_id,
        result=result,
        chart=recommend_chart(result),
    )
