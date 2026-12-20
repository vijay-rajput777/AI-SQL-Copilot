"use client";

import { useState } from "react";
import type { ChartSpec, GenerateResponse, QueryResult } from "@/lib/api/types";
import { ChartPanel } from "./chart-panel";
import { ResultsTable } from "./results-table";

const TABS = ["Results", "Chart", "Explanation"] as const;
type Tab = (typeof TABS)[number];

export function ResultTabs({
  result,
  chart,
  meta,
  sql,
}: {
  result: QueryResult | undefined;
  chart: ChartSpec | null;
  meta: GenerateResponse | null;
  sql: string;
}) {
  const [tab, setTab] = useState<Tab>("Results");
  return (
    <div>
      <div role="tablist" aria-label="Result views" className="mb-3 flex gap-1 border-b border-border">
        {TABS.map((t) => (
          <button
            key={t}
            role="tab"
            type="button"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={`-mb-px border-b-2 px-3 py-1.5 text-sm ${tab === t ? "border-primary text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"}`}
          >
            {t}
          </button>
        ))}
      </div>
      <div role="tabpanel">
        {tab === "Results" &&
          (result ? (
            <ResultsTable columns={result.columns} rows={result.rows} />
          ) : (
            <p className="text-sm text-muted-foreground">Run a query to see results.</p>
          ))}
        {tab === "Chart" &&
          (result ? <ChartPanel spec={chart} result={result} /> : <p className="text-sm text-muted-foreground">Run a query to see a chart.</p>)}
        {tab === "Explanation" && <Explanation meta={meta} sql={sql} />}
      </div>
    </div>
  );
}

function Explanation({ meta, sql }: { meta: GenerateResponse | null; sql: string }) {
  if (!meta) {
    return <p className="text-sm text-muted-foreground">Generate SQL from a question to see how it was built. Hand-written SQL has no explanation.</p>;
  }
  return (
    <div className="space-y-3 text-sm">
      <p>{meta.explanation || "No explanation provided."}</p>
      {meta.tables_used.length > 0 && <p><span className="text-muted-foreground">Tables:</span> {meta.tables_used.join(", ")}</p>}
      {meta.assumptions.length > 0 && (
        <div>
          <p className="text-muted-foreground">Assumptions</p>
          <ul className="list-disc pl-5">{meta.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        </div>
      )}
      {sql.trim() !== meta.sql.trim() && <p className="text-xs text-muted-foreground">The SQL was edited after generation; this explanation describes the original.</p>}
      <p className="text-xs text-muted-foreground">{meta.provider} · {meta.model} · {meta.llm_latency_ms} ms · confidence {Math.round(meta.confidence * 100)}%</p>
    </div>
  );
}
