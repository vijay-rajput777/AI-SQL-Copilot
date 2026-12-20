"use client";

import { useQuery } from "@tanstack/react-query";
import { Badge, Card, ErrorBox, PageHeader, Spinner } from "@/components/layout/ui";
import { api } from "@/lib/api/client";

export default function SettingsPage() {
  const { data, error, isLoading } = useQuery({ queryKey: ["settings"], queryFn: api.settings });
  return (
    <div>
      <PageHeader title="Settings" subtitle="Server configuration (read-only). API keys are never shown." />
      {isLoading && <Spinner />}
      <ErrorBox error={error} />
      {data && (
        <div className="grid gap-4 md:grid-cols-2">
          <Card>
            <h2 className="mb-2 text-sm font-medium text-muted-foreground">AI providers</h2>
            <ul className="space-y-2 text-sm">
              {data.providers.map((p) => (
                <li key={p.name} className="flex items-center justify-between">
                  <span>{p.name} <span className="text-muted-foreground">({p.model})</span>{p.name === data.default_provider && " · default"}</span>
                  <Badge tone={p.configured ? "ok" : "bad"}>{p.configured ? "configured" : "no key"}</Badge>
                </li>
              ))}
            </ul>
          </Card>
          <Card>
            <h2 className="mb-2 text-sm font-medium text-muted-foreground">Query limits</h2>
            <dl className="space-y-1 text-sm">
              <div className="flex justify-between"><dt>Max rows</dt><dd>{data.max_rows}</dd></div>
              <div className="flex justify-between"><dt>Timeout</dt><dd>{data.timeout_ms / 1000}s</dd></div>
            </dl>
          </Card>
        </div>
      )}
    </div>
  );
}
