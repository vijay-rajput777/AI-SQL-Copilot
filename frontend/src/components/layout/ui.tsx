import { ApiError } from "@/lib/api/client";

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <header className="mb-6">
      <h1 className="text-2xl font-semibold">{title}</h1>
      {subtitle && <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>}
    </header>
  );
}

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-lg border border-border bg-card p-4 ${className}`}>{children}</section>;
}

export function ErrorBox({ error }: { error: unknown }) {
  if (!error) return null;
  const err = error instanceof ApiError ? error : null;
  const errors = Array.isArray(err?.details?.errors) ? (err?.details?.errors as unknown[]) : [];
  return (
    <div role="alert" className="rounded-md border border-danger/50 bg-danger/10 p-3 text-sm text-danger">
      <p className="font-medium">{err ? err.message : "Something went wrong"}</p>
      {errors.length > 0 && (
        <ul className="mt-1 list-disc pl-5">
          {errors.map((e, i) => (
            <li key={i}>{String(e)}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <p role="status" className="text-sm text-muted-foreground">
      {label}
    </p>
  );
}

export function Badge({ children, tone = "muted" }: { children: React.ReactNode; tone?: "ok" | "bad" | "muted" }) {
  const cls =
    tone === "ok" ? "bg-success/15 text-success" : tone === "bad" ? "bg-danger/15 text-danger" : "bg-muted text-muted-foreground";
  return <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}>{children}</span>;
}
