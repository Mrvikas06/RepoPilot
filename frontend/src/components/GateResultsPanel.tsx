import type { CheckResultItem } from "@/lib/types";
import { statusBadgeClasses } from "@/lib/theme";

interface GateResultsPanelProps {
  baseline?: Record<string, CheckResultItem>;
  results?: Record<string, CheckResultItem>;
}

export function GateResultsPanel({
  baseline = {},
  results = {},
}: GateResultsPanelProps) {
  const entries = Object.entries(results);

  return (
    <section className="panel p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Verification Gates
        </h2>
        <span className="text-xs text-[var(--text-muted)]">
          {entries.length} {entries.length === 1 ? "check" : "checks"}
        </span>
      </div>

      {entries.length === 0 ? (
        <p className="text-sm text-[var(--text-muted)]">
          No verification gates have run yet.
        </p>
      ) : (
        <ul className="space-y-2.5">
          {entries.map(([name, item]) => {
            const base = baseline[name];
            return (
              <li
                key={name}
                className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3 space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-medium text-[var(--text-primary)]">
                      {name}
                    </span>
                    {base && (
                      <span className="text-[11px] text-[var(--text-muted)]">
                        baseline: {base.status}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    {typeof item.duration_seconds === "number" && (
                      <span className="font-mono text-[11px] text-[var(--text-muted)]">
                        {item.duration_seconds.toFixed(1)}s
                      </span>
                    )}
                    <span
                      className={`rounded-full border px-2 py-0.5 text-xs font-medium ${statusBadgeClasses(item.status)}`}
                    >
                      {item.status}
                    </span>
                  </div>
                </div>
                {(item.stderr || item.stdout) && item.status !== "passed" && (
                  <pre className="max-h-36 overflow-auto rounded bg-[var(--bg-canvas)] p-2 font-mono text-[11px] text-[var(--text-secondary)] whitespace-pre-wrap">
                    {item.stderr || item.stdout}
                  </pre>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
