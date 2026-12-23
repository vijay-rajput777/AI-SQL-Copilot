import type {
  AppSettings,
  ExecuteResponse,
  GenerateResponse,
  Health,
  SampleResult,
  TableDetail,
  TableSummary,
  Validation,
  ApiErrorBody,
  ConversationDetail,
  ConversationSummary,
  Page,
  QueryRun,
  SavedQuery,
  Stats,
} from "./types";

// Public, non-secret base URL of the backend. Secrets never go through the frontend.
const BASE = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") + "/api/v1";

type GenerateOptions = { provider?: string; model?: string; maxRows?: number };

export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
    public status = 0,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError("NETWORK_ERROR", "Cannot reach the backend. Is it running?");
  }
  if (!res.ok) {
    let err: ApiErrorBody = { code: "HTTP_ERROR", message: `Request failed (${res.status})` };
    try {
      err = (await res.json()).error ?? err;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(err.code, err.message, err.details, res.status);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const post = <T>(path: string, body: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

export const api = {
  // /health answers 503 with a normal body when a database is down; show that state.
  health: async (): Promise<Health> => {
    let res: Response;
    try {
      res = await fetch(BASE + "/health");
    } catch {
      throw new ApiError("NETWORK_ERROR", "Cannot reach the backend. Is it running?");
    }
    if (res.status !== 200 && res.status !== 503) {
      throw new ApiError("HTTP_ERROR", `Health check failed (${res.status})`, {}, res.status);
    }
    return (await res.json()) as Health;
  },
  settings: () => request<AppSettings>("/settings"),
  tables: () => request<TableSummary[]>("/schema/tables"),
  table: (name: string) => request<TableDetail>(`/schema/tables/${encodeURIComponent(name)}`),
  sample: (name: string, limit = 20) =>
    request<SampleResult>(`/schema/tables/${encodeURIComponent(name)}/sample?limit=${limit}`),
  generate: (question: string, conversationId?: string | null, opts: GenerateOptions = {}) =>
    post<GenerateResponse>("/queries/generate", {
      question,
      provider: opts.provider || null,
      model: opts.model || null,
      max_rows: opts.maxRows ?? null,
      conversation_id: conversationId ?? null,
    }),
  validate: (sql: string, maxRows?: number) =>
    post<Validation>("/queries/validate", { sql, max_rows: maxRows ?? null }),
  execute: (
    sql: string,
    conversationId?: string | null,
    limits: { maxRows?: number; timeoutMs?: number } = {},
  ) =>
    post<ExecuteResponse>("/queries/execute", {
      sql,
      conversation_id: conversationId ?? null,
      max_rows: limits.maxRows ?? null,
      timeout_ms: limits.timeoutMs ?? null,
    }),
  stats: () => request<Stats>("/stats"),
  conversations: (page = 0) => request<Page<ConversationSummary>>(`/conversations?page=${page}`),
  conversation: (id: string) => request<ConversationDetail>(`/conversations/${id}`),
  deleteConversation: (id: string) => request<void>(`/conversations/${id}`, { method: "DELETE" }),
  history: (params: { status?: string; q?: string; page?: number }) => {
    const qs = new URLSearchParams();
    if (params.status) qs.set("status", params.status);
    if (params.q) qs.set("q", params.q);
    qs.set("page", String(params.page ?? 0));
    return request<Page<QueryRun>>(`/history?${qs}`);
  },
  savedQueries: () => request<SavedQuery[]>("/saved-queries"),
  saveQuery: (body: { name: string; question?: string | null; sql: string }) =>
    post<SavedQuery>("/saved-queries", body),
  deleteSaved: (id: string) => request<void>(`/saved-queries/${id}`, { method: "DELETE" }),
};
