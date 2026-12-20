// Passes SQL from the History page to the Workspace without putting it in the URL.
const KEY = "copilot.workspace.load";

export type Handoff = { sql: string; question?: string | null };

export function stashForWorkspace(h: Handoff): void {
  sessionStorage.setItem(KEY, JSON.stringify(h));
}

export function takeForWorkspace(): Handoff | null {
  const raw = sessionStorage.getItem(KEY);
  if (!raw) return null;
  sessionStorage.removeItem(KEY);
  try {
    const h = JSON.parse(raw) as Handoff;
    return typeof h.sql === "string" ? h : null;
  } catch {
    return null;
  }
}
