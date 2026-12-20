"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Badge, Card, ErrorBox, PageHeader, Spinner } from "@/components/layout/ui";
import { api } from "@/lib/api/client";
import { stashForWorkspace } from "@/lib/handoff";
import type { QueryRun } from "@/lib/api/types";

const TABS = ["History", "Saved queries", "Conversations"] as const;
type Tab = (typeof TABS)[number];
const STATUSES = ["", "success", "validation_error", "db_error", "timeout"];

export default function HistoryPage() {
  const [tab, setTab] = useState<Tab>("History");
  return (
    <div className="mx-auto max-w-5xl">
      <PageHeader title="History" subtitle="Past runs, saved queries and conversations." />
      <div role="tablist" className="mb-4 flex gap-1 border-b border-border">
        {TABS.map((t) => (
          <button
            key={t}
            role="tab"
            type="button"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 px-3 py-1.5 text-sm ${tab === t ? "border-primary" : "border-transparent text-muted-foreground"}`}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "History" && <Runs />}
      {tab === "Saved queries" && <Saved />}
      {tab === "Conversations" && <Conversations />}
    </div>
  );
}

function useOpen() {
  const router = useRouter();
  return (sql: string, question?: string | null) => {
    stashForWorkspace({ sql, question });
    router.push("/workspace");
  };
}

function Runs() {
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const [page, setPage] = useState(0);
  const open = useOpen();
  const runs = useQuery({ queryKey: ["history", status, q, page], queryFn: () => api.history({ status, q, page }) });
  const pages = runs.data ? Math.max(1, Math.ceil(runs.data.total / runs.data.page_size)) : 1;

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        <input
          aria-label="Search history"
          placeholder="Search questions and SQL"
          value={q}
          onChange={(e) => { setQ(e.target.value); setPage(0); }}
          className="min-w-0 flex-1 rounded-md border border-border bg-background px-3 py-2 text-sm"
        />
        <select aria-label="Status filter" value={status} onChange={(e) => { setStatus(e.target.value); setPage(0); }} className="rounded-md border border-border bg-background px-2 text-sm">
          {STATUSES.map((s) => <option key={s} value={s}>{s || "All statuses"}</option>)}
        </select>
      </div>
      {runs.isLoading && <Spinner />}
      <ErrorBox error={runs.error} />
      {runs.data?.items.length === 0 && <p className="text-sm text-muted-foreground">No runs yet. Run a query in the workspace.</p>}
      <ul className="space-y-2">
        {runs.data?.items.map((r: QueryRun) => (
          <li key={r.id}>
            <Card>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  {r.question && <p className="text-sm font-medium">{r.question}</p>}
                  <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-xs text-muted-foreground">{r.sql}</pre>
                  {r.error_message && <p className="mt-1 text-xs text-danger">{r.error_message}</p>}
                  <p className="mt-1 text-xs text-muted-foreground">
                    {new Date(r.created_at).toLocaleString()}
                    {r.row_count !== null && ` · ${r.row_count} rows`}
                    {r.duration_ms !== null && ` · ${r.duration_ms} ms`}
                    {r.provider && ` · ${r.provider}`}
                  </p>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-2">
                  <Badge tone={r.status === "success" ? "ok" : "bad"}>{r.status}</Badge>
                  <button type="button" onClick={() => open(r.sql, r.question)} className="text-xs text-primary hover:underline">Open in workspace</button>
                </div>
              </div>
            </Card>
          </li>
        ))}
      </ul>
      <div className="flex items-center justify-end gap-2 text-sm text-muted-foreground">
        <button type="button" disabled={page === 0} onClick={() => setPage(page - 1)} className="rounded-md border border-border px-2 py-1 disabled:opacity-40">Prev</button>
        <span>Page {page + 1} of {pages}</span>
        <button type="button" disabled={page >= pages - 1} onClick={() => setPage(page + 1)} className="rounded-md border border-border px-2 py-1 disabled:opacity-40">Next</button>
      </div>
    </div>
  );
}

function Saved() {
  const qc = useQueryClient();
  const open = useOpen();
  const saved = useQuery({ queryKey: ["saved"], queryFn: api.savedQueries });
  const del = useMutation({ mutationFn: api.deleteSaved, onSuccess: () => qc.invalidateQueries({ queryKey: ["saved"] }) });
  return (
    <div className="space-y-2">
      {saved.isLoading && <Spinner />}
      <ErrorBox error={saved.error ?? del.error} />
      {saved.data?.length === 0 && <p className="text-sm text-muted-foreground">Nothing saved. Use “Save query” in the workspace.</p>}
      {saved.data?.map((s) => (
        <Card key={s.id}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-sm font-medium">{s.name}</p>
              <pre className="mt-1 overflow-x-auto whitespace-pre-wrap font-mono text-xs text-muted-foreground">{s.sql}</pre>
            </div>
            <div className="flex shrink-0 items-center gap-3">
              <button type="button" onClick={() => open(s.sql, s.question)} className="text-xs text-primary hover:underline">Open</button>
              <button type="button" aria-label={`Delete ${s.name}`} onClick={() => del.mutate(s.id)} className="text-muted-foreground hover:text-danger"><Trash2 className="h-4 w-4" aria-hidden /></button>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}

function Conversations() {
  const qc = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const open = useOpen();
  const list = useQuery({ queryKey: ["conversations"], queryFn: () => api.conversations(0) });
  const detail = useQuery({ queryKey: ["conversation", selected], queryFn: () => api.conversation(selected!), enabled: !!selected });
  const del = useMutation({
    mutationFn: api.deleteConversation,
    onSuccess: () => { setSelected(null); qc.invalidateQueries({ queryKey: ["conversations"] }); },
  });
  return (
    <div className="grid gap-4 md:grid-cols-[18rem_1fr]">
      <div className="space-y-1">
        {list.isLoading && <Spinner />}
        <ErrorBox error={list.error ?? del.error} />
        {list.data?.items.length === 0 && <p className="text-sm text-muted-foreground">No conversations yet.</p>}
        {list.data?.items.map((c) => (
          <div key={c.id} className={`flex items-center justify-between rounded-md px-2 py-1.5 text-sm ${selected === c.id ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`}>
            <button type="button" onClick={() => setSelected(c.id)} className="min-w-0 flex-1 truncate text-left">{c.title}</button>
            <button type="button" aria-label={`Delete conversation ${c.title}`} onClick={() => del.mutate(c.id)} className="ml-2 opacity-70 hover:opacity-100"><Trash2 className="h-4 w-4" aria-hidden /></button>
          </div>
        ))}
      </div>
      <div className="space-y-2">
        {!selected && <p className="text-sm text-muted-foreground">Select a conversation.</p>}
        {detail.data?.messages.map((m) => (
          <Card key={m.id} className={m.role === "user" ? "bg-muted" : ""}>
            <p className="text-xs uppercase text-muted-foreground">{m.role}</p>
            <p className="text-sm">{m.content}</p>
            {m.sql && (
              <>
                <pre className="mt-2 overflow-x-auto whitespace-pre-wrap font-mono text-xs text-muted-foreground">{m.sql}</pre>
                <button type="button" onClick={() => open(m.sql!, null)} className="mt-1 text-xs text-primary hover:underline">Open in workspace</button>
              </>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
