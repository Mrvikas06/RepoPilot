import type { FindingItem } from "@/lib/types";
import { EmptyState } from "@/components/EmptyState";

interface FindingsReportProps {
  findings: FindingItem[];
}

const KIND_STYLES: Record<FindingItem["kind"], string> = {
  security: "border-rose-500/30 bg-rose-500/10 text-rose-300",
  bug: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  performance: "border-sky-500/30 bg-sky-500/10 text-sky-300",
  cleanup: "border-slate-500/30 bg-slate-500/10 text-slate-300",
  docs: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
};

export function FindingsReport({ findings }: FindingsReportProps) {
  return (
    <section className="panel p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Findings Report
        </h2>
        <span className="text-xs text-[var(--text-muted)]">
          {findings.length} {findings.length === 1 ? "finding" : "findings"}
        </span>
      </div>

      {findings.length === 0 ? (
        <EmptyState
          title="No findings recorded yet"
          description="Analysis findings will appear here once the Analyst and Auditor complete."
        />
      ) : (
        <ul className="space-y-3">
          {findings.map((finding) => (
            <li
              key={finding.id}
              className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3.5 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span
                    className={`rounded-full border px-2 py-0.5 text-xs font-medium uppercase ${KIND_STYLES[finding.kind]}`}
                  >
                    {finding.kind}
                  </span>
                  <span className="font-mono text-xs text-[var(--text-primary)]">
                    {finding.path}
                  </span>
                </div>
                <span
                  className={`text-xs font-medium ${
                    finding.confirmed
                      ? "text-emerald-300"
                      : "text-[var(--text-muted)]"
                  }`}
                >
                  {finding.confirmed ? "Confirmed" : "Unconfirmed"}
                </span>
              </div>
              <pre className="overflow-x-auto rounded bg-[var(--bg-canvas)] p-2.5 font-mono text-xs text-[var(--text-secondary)] whitespace-pre-wrap">
                {finding.evidence}
              </pre>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
