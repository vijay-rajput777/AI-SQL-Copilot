"use client";

import { ArrowDown, ArrowUp, Download } from "lucide-react";
import { useMemo, useState } from "react";
import type { ResultColumn } from "@/lib/api/types";
import { downloadCsv, pageCount, paginate, sortRows, toCsv, type SortDir } from "@/lib/table";
import { formatCell } from "@/lib/utils";

const PAGE_SIZE = 25;

export function ResultsTable({
  columns,
  rows,
  csvName = "results.csv",
}: {
  columns: ResultColumn[];
  rows: unknown[][];
  csvName?: string;
}) {
  const [sort, setSort] = useState<{ col: number; dir: SortDir } | null>(null);
  const [page, setPage] = useState(0);

  const sorted = useMemo(() => (sort ? sortRows(rows, sort.col, sort.dir) : rows), [rows, sort]);
  const pages = pageCount(sorted.length, PAGE_SIZE);
  const current = Math.min(page, pages - 1);
  const visible = paginate(sorted, current, PAGE_SIZE);

  if (columns.length === 0) return <p className="text-sm text-muted-foreground">No columns.</p>;

  function toggleSort(col: number) {
    setPage(0);
    setSort((s) => (s?.col !== col ? { col, dir: "asc" } : s.dir === "asc" ? { col, dir: "desc" } : null));
  }

  return (
    <div>
      <div className="max-h-96 overflow-auto rounded-md border border-border">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-muted text-left">
            <tr>
              {columns.map((c, i) => (
                <th
                  key={c.name + i}
                  aria-sort={sort?.col === i ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}
                  className="whitespace-nowrap px-3 py-2 font-medium"
                >
                  <button type="button" onClick={() => toggleSort(i)} className="flex items-center gap-1">
                    {c.name}
                    {sort?.col === i && (sort.dir === "asc" ? <ArrowUp className="h-3 w-3" aria-hidden /> : <ArrowDown className="h-3 w-3" aria-hidden />)}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visible.map((row, i) => (
              <tr key={i} className="border-t border-border">
                {row.map((cell, j) => (
                  <td
                    key={j}
                    className={`whitespace-nowrap px-3 py-1.5 ${cell === null ? "italic text-muted-foreground" : ""} ${columns[j]?.type === "number" ? "text-right tabular-nums" : ""}`}
                  >
                    {formatCell(cell)}
                  </td>
                ))}
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={columns.length} className="px-3 py-4 text-center text-muted-foreground">No rows returned.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="mt-2 flex items-center justify-between text-sm text-muted-foreground">
        <button
          type="button"
          onClick={() => downloadCsv(csvName, toCsv(columns.map((c) => c.name), sorted))}
          className="flex items-center gap-1 rounded-md border border-border px-2 py-1 hover:bg-muted"
        >
          <Download className="h-3.5 w-3.5" aria-hidden /> CSV
        </button>
        <div className="flex items-center gap-2">
          <button type="button" onClick={() => setPage(current - 1)} disabled={current === 0} className="rounded-md border border-border px-2 py-1 disabled:opacity-40">Prev</button>
          <span aria-live="polite">Page {current + 1} of {pages}</span>
          <button type="button" onClick={() => setPage(current + 1)} disabled={current >= pages - 1} className="rounded-md border border-border px-2 py-1 disabled:opacity-40">Next</button>
        </div>
      </div>
    </div>
  );
}
