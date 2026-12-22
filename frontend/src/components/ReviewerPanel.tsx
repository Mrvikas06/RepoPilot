import type { ReviewIssueItem, ReviewVerdict } from "@/lib/types";

interface ReviewerPanelProps {
  review?: ReviewVerdict;
}

const VERDICT_STYLES: Record<ReviewVerdict["verdict"], string> = {
  APPROVED: "border-emerald-700/30 bg-emerald-500/15 text-emerald-900",
  APPROVED_WITH_WARNINGS: "border-amber-700/35 bg-amber-500/20 text-amber-950",
  REJECTED: "border-red-700/30 bg-red-500/15 text-red-900",
  NEEDS_HUMAN_REVIEW: "border-sky-700/30 bg-sky-500/15 text-sky-900",
};

const SEVERITY_STYLES: Record<ReviewIssueItem["severity"], string> = {
  critical: "border-red-700/40 bg-red-500/20 text-red-950",
  high: "border-[#A8441C]/40 bg-[#A8441C]/15 text-[#A8441C]",
  medium: "border-amber-700/35 bg-amber-500/20 text-amber-950",
  low: "border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)]",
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
        <p className="text-sm text-emerald-800">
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
