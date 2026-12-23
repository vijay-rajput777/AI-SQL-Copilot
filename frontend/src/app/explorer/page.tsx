"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Card, ErrorBox, PageHeader, Spinner } from "@/components/layout/ui";
import { ResultsTable } from "@/components/workspace/results-table";
import { api } from "@/lib/api/client";

export default function ExplorerPage() {
  const [selected, setSelected] = useState<string | null>(null);
  const tables = useQuery({ queryKey: ["tables"], queryFn: api.tables });
  const detail = useQuery({ queryKey: ["table", selected], queryFn: () => api.table(selected!), enabled: !!selected });
  const sample = useQuery({ queryKey: ["sample", selected], queryFn: () => api.sample(selected!, 20), enabled: !!selected });

  return (
    <div>
      <PageHeader title="Schema explorer" subtitle="Browse tables, columns, relationships and sample rows." />
      <div className="grid gap-4 lg:grid-cols-[16rem_minmax(0,1fr)]">
        <Card>
          {tables.isLoading && <Spinner />}
          <ErrorBox error={tables.error} />
          <ul className="space-y-1">
            {tables.data?.map((t) => (
              <li key={t.name}>
                <button
                  type="button"
                  onClick={() => setSelected(t.name)}
                  aria-pressed={selected === t.name}
                  className={`flex w-full justify-between rounded-md px-2 py-1.5 text-left text-sm ${selected === t.name ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`}
                >
                  <span>{t.name}</span>
                  <span className="opacity-70">{t.row_count ?? "?"}</span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <div className="min-w-0 space-y-4">
          {!selected && <p className="text-sm text-muted-foreground">Select a table.</p>}
          {detail.isLoading && <Spinner />}
          <ErrorBox error={detail.error} />
          {detail.data && (
            <Card>
              <h2 className="mb-1 text-lg font-medium">{detail.data.name}</h2>
              {detail.data.comment && <p className="mb-3 text-sm text-muted-foreground">{detail.data.comment}</p>}
              <table className="w-full text-sm">
                <thead><tr className="text-left text-muted-foreground"><th className="py-1">Column</th><th>Type</th><th>Null</th><th>Key</th></tr></thead>
                <tbody>
                  {detail.data.columns.map((c) => {
                    const fk = detail.data.foreign_keys.find((f) => f.column === c.name);
                    return (
                      <tr key={c.name} className="border-t border-border">
                        <td className="py-1 font-mono">{c.name}</td>
                        <td className="font-mono text-muted-foreground">{c.type}</td>
                        <td>{c.nullable ? "yes" : "no"}</td>
                        <td>{c.pk ? "PK" : fk ? `→ ${fk.ref_table}.${fk.ref_column}` : ""}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </Card>
          )}
          {sample.data && (
            <Card>
              <h3 className="mb-2 text-sm font-medium text-muted-foreground">Sample rows</h3>
              <ResultsTable columns={sample.data.columns.map((name) => ({ name, type: "unknown" }))} rows={sample.data.rows} />
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
