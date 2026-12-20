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
    model: str | None = None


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


class ValidationResult(BaseModel):
    valid: bool
    errors: list[str]
    normalized_sql: str | None


class ValidateRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20_000)


class ExecuteRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20_000)
    conversation_id: str | None = None
    message_id: str | None = None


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
