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
} from "./types";

// Public, non-secret base URL of the backend. Secrets never go through the frontend.
const BASE = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") + "/api/v1";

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
  generate: (question: string, provider?: string) =>
    post<GenerateResponse>("/queries/generate", { question, provider: provider || null }),
  validate: (sql: string) => post<Validation>("/queries/validate", { sql }),
  execute: (sql: string) => post<ExecuteResponse>("/queries/execute", { sql }),
};
