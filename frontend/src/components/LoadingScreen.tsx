interface LoadingScreenProps {
  title?: string;
  subtitle?: string;
}

const PIPELINE_STAGES = [
  "Analyst",
  "Auditor",
  "Planner",
  "Engineer",
  "Reviewer",
];

export function LoadingScreen({
  title = "Preparing RepoPilot",
  subtitle = "Verifying workspace isolation, repository state, and active runs.",
}: LoadingScreenProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="panel relative overflow-hidden border-2 border-[var(--text-primary)] p-8 md:p-10"
    >
      <div className="flex flex-col items-center text-center space-y-5">
        <div className="relative flex h-16 w-16 items-center justify-center">
          <span className="absolute inset-0 rounded-full border-2 border-[var(--border-subtle)]" />
          <span className="absolute inset-0 rounded-full border-2 border-t-[var(--accent)] border-r-[var(--text-primary)] border-b-transparent border-l-transparent animate-spin" />
          <span className="h-3 w-3 rounded-full bg-[var(--accent)] animate-pulse" />
        </div>

        <div className="space-y-1.5 max-w-md">
          <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[var(--accent)]">
            RepoPilot AI
          </p>
          <h2 className="font-display text-2xl font-normal text-[var(--text-primary)]">
            {title}
          </h2>
          <p className="text-xs text-[var(--text-secondary)]">{subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
          {PIPELINE_STAGES.map((stage, idx) => (
            <span
              key={stage}
              style={{ animationDelay: `${idx * 120}ms` }}
              className="rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-[var(--text-secondary)] animate-pulse"
            >
              {stage}
            </span>
          ))}
        </div>

        <div className="grid w-full max-w-2xl gap-3 pt-2 sm:grid-cols-3">
          {[0, 1, 2].map((slot) => (
            <div
              key={slot}
              className="h-14 rounded-[13px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)]/70 animate-pulse"
            />
          ))}
        </div>
      </div>
    </div>
  );
}
