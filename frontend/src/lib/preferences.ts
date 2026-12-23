// Per-browser preferences. The server's limits stay the ceiling; these can only lower them.
const KEY = "copilot.preferences";

export type ProviderName = "openai" | "gemini";

export type Preferences = {
  provider?: ProviderName;
  models: Partial<Record<ProviderName, string>>;
  maxRows?: number;
  timeoutMs?: number;
};

const positiveInt = (v: unknown, min: number) =>
  typeof v === "number" && Number.isInteger(v) && v >= min ? v : undefined;

const modelName = (v: unknown) =>
  typeof v === "string" && /^[A-Za-z0-9._:-]{1,100}$/.test(v) ? v : undefined;

// Drops anything the backend would reject, so a bad stored value cannot break every request.
export function sanitize(raw: unknown): Preferences {
  const p = (raw ?? {}) as Partial<Preferences>;
  return {
    provider: p.provider === "openai" || p.provider === "gemini" ? p.provider : undefined,
    models: { openai: modelName(p.models?.openai), gemini: modelName(p.models?.gemini) },
    maxRows: positiveInt(p.maxRows, 1),
    timeoutMs: positiveInt(p.timeoutMs, 1000),
  };
}

export function loadPreferences(): Preferences {
  try {
    return sanitize(JSON.parse(localStorage.getItem(KEY) ?? "{}"));
  } catch {
    return sanitize({});
  }
}

export function savePreferences(p: Preferences): void {
  localStorage.setItem(KEY, JSON.stringify(sanitize(p)));
}
