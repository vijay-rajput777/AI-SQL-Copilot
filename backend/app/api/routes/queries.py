from fastapi import APIRouter

from app.api.deps import (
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
from app.services.sql_generation import generate_sql

router = APIRouter(prefix="/queries", tags=["queries"])


@router.post("/generate", response_model=GenerateResponse)
def generate(
    body: GenerateRequest,
    settings: SettingsDep,
    schema: SchemaServiceDep,
    make_provider: ProviderFactoryDep,
) -> GenerateResponse:
    provider = make_provider(settings, body.provider, body.model)
    return generate_sql(body.question, schema, provider, settings.max_result_rows)


@router.post("/validate", response_model=ValidationResult)
def validate(body: ValidateRequest, validator: SqlValidatorDep) -> ValidationResult:
    return validator.validate(body.sql)


@router.post("/execute", response_model=ExecuteResponse)
def execute(
    body: ExecuteRequest, validator: SqlValidatorDep, executor: QueryExecutorDep
) -> ExecuteResponse:
    # Always re-validate: the SQL may have been edited by the user since generation.
    check = validator.validate(body.sql)
    if not check.valid or check.normalized_sql is None:
        raise SqlValidationError("SQL failed validation", {"errors": check.errors})
    run_id, result = executor.execute(check.normalized_sql)
    return ExecuteResponse(
        run_id=run_id, sql=check.normalized_sql, result=result, chart=recommend_chart(result)
    )


@router.post("/ask", response_model=AskResponse)
def ask(
    body: GenerateRequest,
    settings: SettingsDep,
    schema: SchemaServiceDep,
    make_provider: ProviderFactoryDep,
    validator: SqlValidatorDep,
    executor: QueryExecutorDep,
) -> AskResponse:
    provider = make_provider(settings, body.provider, body.model)
    generated = generate_sql(body.question, schema, provider, settings.max_result_rows)
    check = validator.validate(generated.sql)
    base = generated.model_dump()
    if not check.valid or check.normalized_sql is None:
        error = {"code": SqlValidationError.code, "message": "Generated SQL failed validation"}
        return AskResponse(**base, status="invalid", validation=check, error=error)
    try:
        run_id, result = executor.execute(check.normalized_sql)
    except AppError as exc:
        return AskResponse(
            **base,
            status="error",
            validation=check,
            error={"code": exc.code, "message": exc.message, "details": exc.details},
        )
    return AskResponse(
        **base,
        status="ok",
        validation=check,
        run_id=run_id,
        result=result,
        chart=recommend_chart(result),
    )
