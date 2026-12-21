import type { ReviewIssueItem, ReviewVerdict } from "@/lib/types";

interface ReviewerPanelProps {
  review?: ReviewVerdict;
}

const VERDICT_STYLES: Record<ReviewVerdict["verdict"], string> = {
  APPROVED: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
  APPROVED_WITH_WARNINGS: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  REJECTED: "border-rose-500/30 bg-rose-500/10 text-rose-300",
  NEEDS_HUMAN_REVIEW: "border-sky-500/30 bg-sky-500/10 text-sky-300",
};

const SEVERITY_STYLES: Record<ReviewIssueItem["severity"], string> = {
  critical: "border-rose-500/40 bg-rose-500/15 text-rose-300",
  high: "border-orange-500/30 bg-orange-500/10 text-orange-300",
  medium: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  low: "border-slate-500/30 bg-slate-500/10 text-slate-300",
};

export function ReviewerPanel({ review }: ReviewerPanelProps) {
  return (
    <section className="panel p-5">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Independent Review
        </h2>
        {review && (
          <span
            className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${VERDICT_STYLES[review.verdict]}`}
          >
            {review.verdict}
          </span>
        )}
      </div>

      {!review ? (
        <p className="text-sm text-[var(--text-muted)]">
          Reviewer verdict not available yet.
        </p>
      ) : review.issues.length === 0 ? (
        <p className="text-sm text-emerald-300/90">
          No blocking or advisory issues reported by the reviewer.
        </p>
      ) : (
        <ul className="space-y-3">
          {review.issues.map((issue, idx) => (
            <li
              key={`${issue.path}-${idx}`}
              className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3.5 space-y-1.5"
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`rounded-full border px-2 py-0.5 text-xs font-medium uppercase ${SEVERITY_STYLES[issue.severity]}`}
                >
                  {issue.severity}
                </span>
                <span className="font-mono text-xs text-[var(--text-primary)]">
                  {issue.path}
                </span>
              </div>
              <p className="text-xs text-[var(--text-secondary)]">
                {issue.problem}
              </p>
              {issue.fix && (
                <p className="text-xs text-[var(--text-muted)]">
                  Suggested fix: {issue.fix}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
