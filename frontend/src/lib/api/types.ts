export type ApiErrorBody = { code: string; message: string; details?: Record<string, unknown> };

export type TableSummary = {
  name: string;
  schema_name: string;
  row_count: number | null;
  comment: string | null;
};
export type ColumnInfo = {
  name: string;
  type: string;
  nullable: boolean;
  pk: boolean;
  comment: string | null;
};
export type ForeignKeyInfo = { column: string; ref_table: string; ref_column: string };
export type TableDetail = {
  name: string;
  comment: string | null;
  columns: ColumnInfo[];
  foreign_keys: ForeignKeyInfo[];
  indexes: string[];
};
export type SampleResult = { columns: string[]; rows: unknown[][]; row_count: number };

export type Validation = { valid: boolean; errors: string[]; normalized_sql: string | null };
export type ResultColumn = { name: string; type: string };
export type QueryResult = {
  columns: ResultColumn[];
  rows: unknown[][];
  row_count: number;
  truncated: boolean;
  duration_ms: number;
};
export type ChartSpec = {
  type: "bar" | "line" | "pie" | "scatter";
  x: string;
  y: string[];
  reason: string;
};
export type GenerateResponse = {
  sql: string;
  explanation: string;
  tables_used: string[];
  assumptions: string[];
  confidence: number;
  provider: string;
  model: string;
  llm_latency_ms: number;
};
export type ExecuteResponse = {
  run_id: string;
  sql: string;
  result: QueryResult;
  chart: ChartSpec | null;
};

export type Health = {
  status: "ok" | "degraded";
  environment: string;
  demo_db: "ok" | "unavailable";
  app_db: "ok" | "unavailable";
  ai_providers_configured: string[];
};
export type AppSettings = {
  default_provider: string;
  providers: { name: string; model: string; configured: boolean }[];
  max_rows: number;
  timeout_ms: number;
};
