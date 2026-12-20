"use client";

import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer,
  Scatter, ScatterChart, Cell, Tooltip, XAxis, YAxis,
} from "recharts";
import type { ChartSpec, QueryResult } from "@/lib/api/types";

const COLORS = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#06b6d4", "#a855f7", "#ec4899", "#84cc16"];

/** Turn rows into objects keyed by column name for Recharts. */
export function toObjects(result: QueryResult): Record<string, unknown>[] {
  return result.rows.map((row) => Object.fromEntries(result.columns.map((c, i) => [c.name, row[i]])));
}

export function ChartPanel({ spec, result }: { spec: ChartSpec | null; result: QueryResult }) {
  if (!spec) {
    return <p className="text-sm text-muted-foreground">No chart fits this result. Try a query with a category or date plus a number.</p>;
  }
  const data = toObjects(result);
  const axis = { stroke: "var(--muted-foreground)", fontSize: 12 };
  return (
    <div>
      <p className="mb-2 text-xs text-muted-foreground">{spec.type} chart · {spec.reason}</p>
      <div className="h-80 w-full" role="img" aria-label={`${spec.type} chart of ${spec.y.join(", ")} by ${spec.x}`}>
        <ResponsiveContainer>
          {spec.type === "bar" ? (
            <BarChart data={data}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
              <XAxis dataKey={spec.x} {...axis} /><YAxis {...axis} /><Tooltip /><Legend />
              {spec.y.map((k, i) => <Bar key={k} dataKey={k} fill={COLORS[i % COLORS.length]} />)}
            </BarChart>
          ) : spec.type === "line" ? (
            <LineChart data={data}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
              <XAxis dataKey={spec.x} {...axis} /><YAxis {...axis} /><Tooltip /><Legend />
              {spec.y.map((k, i) => <Line key={k} dataKey={k} stroke={COLORS[i % COLORS.length]} dot={false} />)}
            </LineChart>
          ) : spec.type === "pie" ? (
            <PieChart>
              <Tooltip /><Legend />
              <Pie data={data} dataKey={spec.y[0]} nameKey={spec.x} outerRadius={110}>
                {data.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
            </PieChart>
          ) : (
            <ScatterChart>
              <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" />
              <XAxis dataKey={spec.x} name={spec.x} type="number" {...axis} />
              <YAxis dataKey={spec.y[0]} name={spec.y[0]} type="number" {...axis} />
              <Tooltip /><Scatter data={data} fill={COLORS[0]} />
            </ScatterChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
