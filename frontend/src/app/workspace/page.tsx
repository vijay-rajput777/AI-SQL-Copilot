"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { Play, Sparkles } from "lucide-react";
import { useRef, useState } from "react";
import { Badge, Card, ErrorBox, PageHeader } from "@/components/layout/ui";
import { ResultsTable } from "@/components/workspace/results-table";
import { SqlEditor } from "@/components/workspace/sql-editor";
import { api } from "@/lib/api/client";
import type { GenerateResponse } from "@/lib/api/types";

const EXAMPLES = [
  "Top 10 customers by total spending",
  "Monthly revenue for the last 12 months",
  "Which product categories sell best?",
];

export default function WorkspacePage() {
  const [question, setQuestion] = useState("");
  const [sql, setSql] = useState("SELECT * FROM customers LIMIT 10");
  const [meta, setMeta] = useState<GenerateResponse | null>(null);
  const [provider, setProvider] = useState("");

  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings });

  const generate = useMutation({
    mutationFn: () => api.generate(question, provider || undefined),
    onSuccess: (r) => {
      setSql(r.sql);
      setMeta(r);
      validate.mutate(r.sql);
    },
  });
  const validate = useMutation({ mutationFn: (s: string) => api.validate(s) });
  const execute = useMutation({ mutationFn: (s: string) => api.execute(s) });

  // The editor's Ctrl+Enter shortcut is registered once, so read the latest SQL via a ref.
  const sqlRef = useRef(sql);
  sqlRef.current = sql;
  const run = () => execute.mutate(sqlRef.current);

  const result = execute.data?.result;
  return (
    <div className="mx-auto max-w-5xl space-y-4">
      <PageHeader title="Workspace" subtitle="Describe what you want, review the SQL, then run it." />

      <Card>
        <label htmlFor="question" className="mb-2 block text-sm font-medium">Your question</label>
        <div className="flex gap-2">
          <input
            id="question"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && question.trim().length >= 3 && generate.mutate()}
            placeholder="e.g. Top 10 customers by total spending"
            className="min-w-0 flex-1 rounded-md border border-border bg-background px-3 py-2 text-sm"
          />
          <select
            aria-label="AI provider"
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            className="rounded-md border border-border bg-background px-2 text-sm"
          >
            <option value="">Default</option>
            {settings.data?.providers.map((p) => (
              <option key={p.name} value={p.name} disabled={!p.configured}>{p.name}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => generate.mutate()}
            disabled={question.trim().length < 3 || generate.isPending}
            className="flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" aria-hidden />
            {generate.isPending ? "Generating…" : "Generate SQL"}
          </button>
        </div>
        <div className="mt-2 flex flex-wrap gap-2">
          {EXAMPLES.map((e) => (
            <button key={e} type="button" onClick={() => setQuestion(e)} className="rounded-full bg-muted px-3 py-1 text-xs text-muted-foreground hover:text-foreground">{e}</button>
          ))}
        </div>
        <div className="mt-3"><ErrorBox error={generate.error} /></div>
      </Card>

      <Card>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-sm font-medium">SQL</h2>
          <div className="flex items-center gap-2">
            {validate.data && <Badge tone={validate.data.valid ? "ok" : "bad"}>{validate.data.valid ? "valid" : "invalid"}</Badge>}
            <button type="button" onClick={() => validate.mutate(sql)} className="rounded-md border border-border px-3 py-1.5 text-sm hover:bg-muted">Validate</button>
            <button
              type="button"
              onClick={run}
              disabled={execute.isPending || !sql.trim()}
              className="flex items-center gap-2 rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground disabled:opacity-50"
            >
              <Play className="h-4 w-4" aria-hidden />
              {execute.isPending ? "Running…" : "Run (Ctrl+Enter)"}
            </button>
          </div>
        </div>
        <SqlEditor value={sql} onChange={(v) => { setSql(v); }} onRun={run} />
        {validate.data && !validate.data.valid && (
          <ul role="alert" className="mt-2 list-disc pl-5 text-sm text-danger">
            {validate.data.errors.map((e) => <li key={e}>{e}</li>)}
          </ul>
        )}
        {meta && (
          <div className="mt-3 space-y-1 text-sm text-muted-foreground">
            <p>{meta.explanation}</p>
            {meta.assumptions.length > 0 && <p>Assumptions: {meta.assumptions.join("; ")}</p>}
            <p>{meta.provider} · {meta.model} · {meta.llm_latency_ms} ms · confidence {Math.round(meta.confidence * 100)}%</p>
          </div>
        )}
      </Card>

      <Card>
        <h2 className="mb-2 text-sm font-medium">Results</h2>
        <ErrorBox error={execute.error} />
        {execute.isPending && <p role="status" className="text-sm text-muted-foreground">Running query…</p>}
        {result && (
          <>
            <p className="mb-2 text-xs text-muted-foreground">
              {result.row_count} row{result.row_count === 1 ? "" : "s"}{result.truncated && " (truncated)"} · {result.duration_ms} ms
            </p>
            <ResultsTable columns={result.columns} rows={result.rows} />
          </>
        )}
        {!result && !execute.isPending && !execute.error && <p className="text-sm text-muted-foreground">Run a query to see results.</p>}
      </Card>
    </div>
  );
}
