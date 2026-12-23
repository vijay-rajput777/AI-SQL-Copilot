from pydantic import BaseModel, Field


class TableSummary(BaseModel):
    name: str
    schema_name: str
    row_count: int | None
    comment: str | None


class ColumnInfo(BaseModel):
    name: str
    type: str
    nullable: bool
    pk: bool
    comment: str | None


class ForeignKeyInfo(BaseModel):
    column: str
    ref_table: str
    ref_column: str


class TableDetail(BaseModel):
    name: str
    comment: str | None
    columns: list[ColumnInfo]
    foreign_keys: list[ForeignKeyInfo]
    indexes: list[str]


class SampleResult(BaseModel):
    columns: list[str]
    rows: list[list[object]]
    row_count: int


class GenerateRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    conversation_id: str | None = None
    provider: str | None = None
    # The model name ends up in the provider's request URL, so restrict its characters.
    model: str | None = Field(default=None, max_length=100, pattern=r"^[A-Za-z0-9._:-]+$")
    # Per-request preferences. They can only lower the server's limits, never raise them.
    max_rows: int | None = Field(default=None, ge=1)
    timeout_ms: int | None = Field(default=None, ge=1000)


class LlmSqlOutput(BaseModel):
    sql: str = Field(min_length=1)
    explanation: str = ""
    tables_used: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0, le=1)


class GenerateResponse(LlmSqlOutput):
    provider: str
    model: str
    llm_latency_ms: int
    conversation_id: str | None = None
    message_id: str | None = None


class ValidationResult(BaseModel):
    valid: bool
    errors: list[str]
    normalized_sql: str | None


class ValidateRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20_000)
    max_rows: int | None = Field(default=None, ge=1)


class ExecuteRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20_000)
    conversation_id: str | None = None
    message_id: str | None = None
    max_rows: int | None = Field(default=None, ge=1)
    timeout_ms: int | None = Field(default=None, ge=1000)


class ResultColumn(BaseModel):
    name: str
    type: str  # number | string | boolean | date | datetime | time | json | unknown


class QueryResult(BaseModel):
    columns: list[ResultColumn]
    rows: list[list[object]]
    row_count: int
    truncated: bool
    duration_ms: int


class ChartSpec(BaseModel):
    type: str  # bar | line | pie | scatter
    x: str
    y: list[str]
    reason: str


class ExecuteResponse(BaseModel):
    run_id: str
    sql: str
    result: QueryResult
    chart: ChartSpec | None = None


class AskResponse(GenerateResponse):
    status: str  # ok | invalid | error
    validation: ValidationResult
    run_id: str | None = None
    result: QueryResult | None = None
    chart: ChartSpec | None = None
    error: dict[str, object] | None = None


# ---- conversations, history, saved queries, stats ----------------------------------------


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    sql: str | None
    explanation: str | None
    created_at: str


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class ConversationDetail(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: list[MessageOut]


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


class QueryRunOut(BaseModel):
    id: str
    conversation_id: str | None
    question: str | None
    sql: str
    provider: str | None
    model: str | None
    status: str
    error_code: str | None
    error_message: str | None
    row_count: int | None
    duration_ms: int | None
    llm_latency_ms: int | None
    created_at: str


class SavedQueryIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    question: str | None = Field(default=None, max_length=2000)
    sql: str = Field(min_length=1, max_length=20_000)
    chart_spec: dict[str, object] | None = None


class SavedQueryPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)


class SavedQueryOut(SavedQueryIn):
    id: str
    created_at: str


class ProviderStat(BaseModel):
    provider: str
    runs: int


class Stats(BaseModel):
    total_runs: int
    success_runs: int
    success_rate: float
    avg_duration_ms: float | None
    avg_llm_latency_ms: float | None
    conversations: int
    saved_queries: int
    by_provider: list[ProviderStat]
