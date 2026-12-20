import type { ResultColumn } from "@/lib/api/types";
import { formatCell } from "@/lib/utils";

export function ResultsTable({ columns, rows }: { columns: ResultColumn[]; rows: unknown[][] }) {
  if (columns.length === 0) return <p className="text-sm text-muted-foreground">No columns.</p>;
  return (
    <div className="max-h-96 overflow-auto rounded-md border border-border">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-muted text-left">
          <tr>
            {columns.map((c) => (
              <th key={c.name} className="whitespace-nowrap px-3 py-2 font-medium">{c.name}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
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
  );
}
