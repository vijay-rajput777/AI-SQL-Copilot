import time

from app.ai.base import LlmProvider
from app.core.errors import LlmOutputInvalidError
from app.models.schemas import GenerateResponse
from app.prompts.builder import (
    build_retry_prompt,
    build_system_prompt,
    parse_llm_output,
)
from app.services.schema_service import SchemaService

MAX_ATTEMPTS = 2


def generate_sql(
    question: str,
    schema: SchemaService,
    provider: LlmProvider,
    max_rows: int,
) -> GenerateResponse:
    system = build_system_prompt(question, schema.all_details(), max_rows)
    user = f"Question: {question}"
    started = time.perf_counter()
    last_error: LlmOutputInvalidError | None = None
    for _ in range(MAX_ATTEMPTS):
        raw = provider.complete(system, user)
        try:
            out = parse_llm_output(raw)
        except LlmOutputInvalidError as exc:
            last_error = exc
            user = build_retry_prompt(question, raw, exc.message)
            continue
        return GenerateResponse(
            **out.model_dump(),
            provider=provider.name,
            model=provider.model,
            llm_latency_ms=int((time.perf_counter() - started) * 1000),
        )
    assert last_error is not None
    raise last_error
