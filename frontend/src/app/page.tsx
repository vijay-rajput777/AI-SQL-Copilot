"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Badge, Card, ErrorBox, PageHeader, Spinner } from "@/components/layout/ui";
import { api } from "@/lib/api/client";

export default function DashboardPage() {
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const tables = useQuery({ queryKey: ["tables"], queryFn: api.tables });
  const stats = useQuery({ queryKey: ["stats"], queryFn: api.stats });

  return (
    <div>
      <PageHeader title="Dashboard" subtitle="Ask questions in plain English, review the SQL, run it safely." />
      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <h2 className="mb-2 text-sm font-medium text-muted-foreground">System</h2>
          {health.isLoading && <Spinner />}
          {health.error && <ErrorBox error={health.error} />}
          {health.data && (
            <ul className="space-y-1 text-sm">
              <li className="flex justify-between">Analytics DB <Badge tone={health.data.demo_db === "ok" ? "ok" : "bad"}>{health.data.demo_db}</Badge></li>
              <li className="flex justify-between">App DB <Badge tone={health.data.app_db === "ok" ? "ok" : "bad"}>{health.data.app_db}</Badge></li>
              <li className="flex justify-between">AI providers <Badge tone={health.data.ai_providers_configured.length ? "ok" : "bad"}>{health.data.ai_providers_configured.join(", ") || "none"}</Badge></li>
            </ul>
          )}
        </Card>
        <Card>
          <h2 className="mb-2 text-sm font-medium text-muted-foreground">Data</h2>
          {tables.isLoading && <Spinner />}
          {tables.error && <ErrorBox error={tables.error} />}
          {tables.data && <p className="text-3xl font-semibold">{tables.data.length} <span className="text-sm font-normal text-muted-foreground">tables</span></p>}
        </Card>
        <Card>
          <h2 className="mb-2 text-sm font-medium text-muted-foreground">Start</h2>
          <Link href="/workspace" className="inline-block rounded-md bg-primary px-3 py-2 text-sm text-primary-foreground">Open workspace</Link>
        </Card>
      </div>
      <h2 className="mb-2 mt-6 text-sm font-medium text-muted-foreground">Usage</h2>
      {stats.error && <ErrorBox error={stats.error} />}
      {stats.data && (
        <div className="grid gap-4 md:grid-cols-4">
          <Card><p className="text-3xl font-semibold">{stats.data.total_runs}</p><p className="text-sm text-muted-foreground">query runs</p></Card>
          <Card><p className="text-3xl font-semibold">{Math.round(stats.data.success_rate * 100)}%</p><p className="text-sm text-muted-foreground">success rate</p></Card>
          <Card><p className="text-3xl font-semibold">{stats.data.avg_duration_ms === null ? "–" : `${Math.round(stats.data.avg_duration_ms)} ms`}</p><p className="text-sm text-muted-foreground">avg query time</p></Card>
          <Card><p className="text-3xl font-semibold">{stats.data.conversations}</p><p className="text-sm text-muted-foreground">conversations · {stats.data.saved_queries} saved</p></Card>
        </div>
      )}
    </div>
  );
}
