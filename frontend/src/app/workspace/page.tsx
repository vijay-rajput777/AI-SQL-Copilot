"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { Play, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge, Card, ErrorBox, PageHeader } from "@/components/layout/ui";
import { ResultTabs } from "@/components/workspace/result-tabs";
import { SqlEditor } from "@/components/workspace/sql-editor";
import { api } from "@/lib/api/client";
import { takeForWorkspace } from "@/lib/handoff";
import { loadPreferences } from "@/lib/preferences";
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
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [savedName, setSavedName] = useState<string | null>(null);

  // SQL opened from the History page.
  useEffect(() => {
    const h = takeForWorkspace();
    if (h) {
      setSql(h.sql);
      if (h.question) setQuestion(h.question);
    }
  }, []);

  const settings = useQuery({ queryKey: ["settings"], queryFn: api.settings });

  // Preferences are read at call time, so changes made on the Settings page apply at once.
  const generate = useMutation({
    mutationFn: () => {
      const prefs = loadPreferences();
      const name = provider || prefs.provider || settings.data?.default_provider;
      return api.generate(question, conversationId, {
        provider: name,
        model: name === "openai" || name === "gemini" ? prefs.models[name] : undefined,
        maxRows: prefs.maxRows,
      });
    },
    onSuccess: (r) => {
      setSql(r.sql);
      setMeta(r);
      if (r.conversation_id) setConversationId(r.conversation_id);
      validate.mutate(r.sql);
    },
  });
  const validate = useMutation({ mutationFn: (s: string) => api.validate(s, loadPreferences().maxRows) });
  const execute = useMutation({
    mutationFn: (s: string) => api.execute(s, conversationId, loadPreferences()),
  });
  const save = useMutation({
    mutationFn: (name: string) => api.saveQuery({ name, question: question || null, sql }),
    onSuccess: () => setSavedName(null),
  });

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
          {conversationId && (
            <button type="button" onClick={() => { setConversationId(null); setMeta(null); }} className="rounded-md border border-border px-3 text-sm hover:bg-muted">New conversation</button>
          )}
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
          <h2 className="text-sm font-medium">SQL{conversationId && <span className="ml-2 font-normal text-muted-foreground">· follow-ups use earlier questions as context</span>}</h2>
          <div className="flex items-center gap-2">
            {validate.data && <Badge tone={validate.data.valid ? "ok" : "bad"}>{validate.data.valid ? "valid" : "invalid"}</Badge>}
            <button type="button" onClick={() => setSavedName(question.slice(0, 60) || "Untitled query")} className="rounded-md border border-border px-3 py-1.5 text-sm hover:bg-muted">Save query</button>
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
        {savedName !== null && (
          <form className="mb-2 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (savedName.trim()) save.mutate(savedName.trim()); }}>
            <input aria-label="Saved query name" autoFocus value={savedName} onChange={(e) => setSavedName(e.target.value)} className="min-w-0 flex-1 rounded-md border border-border bg-background px-3 py-1.5 text-sm" />
            <button type="submit" disabled={save.isPending} className="rounded-md bg-primary px-3 py-1.5 text-sm text-primary-foreground">Save</button>
            <button type="button" onClick={() => setSavedName(null)} className="rounded-md border border-border px-3 py-1.5 text-sm">Cancel</button>
          </form>
        )}
        {save.isSuccess && savedName === null && <p role="status" className="mb-2 text-xs text-success">Saved. Find it under History → Saved queries.</p>}
        <ErrorBox error={save.error} />
        <SqlEditor value={sql} onChange={(v) => { setSql(v); }} onRun={run} />
        {validate.data && !validate.data.valid && (
          <ul role="alert" className="mt-2 list-disc pl-5 text-sm text-danger">
            {validate.data.errors.map((e) => <li key={e}>{e}</li>)}
          </ul>
        )}
      </Card>

      <Card>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-sm font-medium">Output</h2>
          {result && (
            <p className="text-xs text-muted-foreground">
              {result.row_count} row{result.row_count === 1 ? "" : "s"}{result.truncated && " (truncated)"} · query {result.duration_ms} ms
            </p>
          )}
        </div>
        <ErrorBox error={execute.error} />
        {execute.isPending && <p role="status" className="text-sm text-muted-foreground">Running query…</p>}
        <ResultTabs result={result} chart={execute.data?.chart ?? null} meta={meta} sql={sql} />
      </Card>
    </div>
  );
}
