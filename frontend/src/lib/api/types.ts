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
  conversation_id?: string | null;
  message_id?: string | null;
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

export type Page<T> = { items: T[]; total: number; page: number; page_size: number };
export type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  sql: string | null;
  explanation: string | null;
  created_at: string;
};
export type ConversationSummary = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
};
export type ConversationDetail = Omit<ConversationSummary, "message_count"> & { messages: Message[] };
export type QueryRun = {
  id: string;
  conversation_id: string | null;
  question: string | null;
  sql: string;
  provider: string | null;
  model: string | null;
  status: string;
  error_code: string | null;
  error_message: string | null;
  row_count: number | null;
  duration_ms: number | null;
  llm_latency_ms: number | null;
  created_at: string;
};
export type SavedQuery = {
  id: string;
  name: string;
  question: string | null;
  sql: string;
  chart_spec: Record<string, unknown> | null;
  created_at: string;
};
export type Stats = {
  total_runs: number;
  success_runs: number;
  success_rate: number;
  avg_duration_ms: number | null;
  avg_llm_latency_ms: number | null;
  conversations: number;
  saved_queries: number;
  by_provider: { provider: string; runs: number }[];
};
