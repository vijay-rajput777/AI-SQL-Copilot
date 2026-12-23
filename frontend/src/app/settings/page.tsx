"use client";

import { useQuery } from "@tanstack/react-query";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Badge, Card, ErrorBox, PageHeader, Spinner } from "@/components/layout/ui";
import { api } from "@/lib/api/client";
import type { AppSettings } from "@/lib/api/types";
import { loadPreferences, savePreferences, type ProviderName } from "@/lib/preferences";

const field = "w-full rounded-md border border-border bg-background px-3 py-1.5 text-sm";

export default function SettingsPage() {
  const { data, error, isLoading } = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Settings" subtitle="Saved in this browser. API keys stay on the server and are never shown." />
      {isLoading && <Spinner />}
      <ErrorBox error={error} />
      {data && <SettingsForm server={data} />}
    </div>
  );
}

function SettingsForm({ server }: { server: AppSettings }) {
  const [provider, setProvider] = useState("");
  const [models, setModels] = useState<Record<string, string>>({});
  const [maxRows, setMaxRows] = useState("");
  const [timeout, setTimeoutSeconds] = useState("");
  const [saved, setSaved] = useState(false);
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const p = loadPreferences();
    setProvider(p.provider ?? "");
    setModels({ openai: p.models.openai ?? "", gemini: p.models.gemini ?? "" });
    setMaxRows(p.maxRows ? String(p.maxRows) : "");
    setTimeoutSeconds(p.timeoutMs ? String(p.timeoutMs / 1000) : "");
    setMounted(true);
  }, []);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    savePreferences({
      provider: (provider || undefined) as ProviderName | undefined,
      models: { openai: models.openai?.trim(), gemini: models.gemini?.trim() },
      maxRows: maxRows ? Number(maxRows) : undefined,
      timeoutMs: timeout ? Number(timeout) * 1000 : undefined,
    });
    setSaved(true);
  };

  return (
    <form onSubmit={submit} onChange={() => setSaved(false)} className="space-y-4">
      <Card>
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">AI</h2>
        <label className="block text-sm">
          Default provider
          <select value={provider} onChange={(e) => setProvider(e.target.value)} className={`mt-1 ${field}`}>
            <option value="">Server default ({server.default_provider})</option>
            {server.providers.map((p) => (
              <option key={p.name} value={p.name}>{p.name}</option>
            ))}
          </select>
        </label>
        {server.providers.map((p) => (
          <label key={p.name} className="mt-3 block text-sm">
            <span className="flex items-center justify-between">
              {p.name} model
              <Badge tone={p.configured ? "ok" : "bad"}>{p.configured ? "configured" : "no key"}</Badge>
            </span>
            <input
              value={models[p.name] ?? ""}
              onChange={(e) => setModels({ ...models, [p.name]: e.target.value })}
              placeholder={p.model}
              pattern="[A-Za-z0-9._:\-]+"
              maxLength={100}
              className={`mt-1 ${field}`}
            />
          </label>
        ))}
      </Card>
      <Card>
        <h2 className="mb-3 text-sm font-medium text-muted-foreground">Query limits</h2>
        <label className="block text-sm">
          Max rows (server limit {server.max_rows})
          <input type="number" min={1} max={server.max_rows} value={maxRows} onChange={(e) => setMaxRows(e.target.value)} placeholder={String(server.max_rows)} className={`mt-1 ${field}`} />
        </label>
        <label className="mt-3 block text-sm">
          Timeout in seconds (server limit {server.timeout_ms / 1000})
          <input type="number" min={1} max={server.timeout_ms / 1000} value={timeout} onChange={(e) => setTimeoutSeconds(e.target.value)} placeholder={String(server.timeout_ms / 1000)} className={`mt-1 ${field}`} />
        </label>
      </Card>
      <Card>
        <label className="block text-sm">
          Theme
          <select value={mounted ? theme : "dark"} onChange={(e) => setTheme(e.target.value)} className={`mt-1 ${field}`}>
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </select>
        </label>
      </Card>
      <div className="flex items-center gap-3">
        <button type="submit" className="rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground">Save settings</button>
        {saved && <span role="status" className="text-sm text-success">Saved.</span>}
      </div>
    </form>
  );
}
