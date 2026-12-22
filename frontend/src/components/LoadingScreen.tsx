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
      className="panel relative overflow-hidden border-2 border-[var(--text-primary)] p-8 md:p-12"
    >
      <div className="flex flex-col items-center text-center space-y-6">
        <div className="relative flex h-24 w-24 items-center justify-center">
          <div className="absolute inset-0 rounded-full border border-dashed border-[var(--border-subtle)] animate-orbit-slow" />
          <div className="absolute inset-2 rounded-full border-2 border-t-[var(--accent)] border-r-[var(--text-primary)] border-b-transparent border-l-transparent animate-spin" />
          <div className="absolute inset-4 rounded-full border border-dotted border-[var(--accent)]/60 animate-orbit-reverse" />
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-[var(--text-primary)] shadow-[3px_3px_0px_0px_#A8441C]">
            <span className="h-2.5 w-2.5 rounded-full bg-[#F6EBC8] animate-pulse" />
          </div>
        </div>

        <div className="space-y-2 max-w-md">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[var(--accent)]">
            RepoPilot AI · Isolated Pipeline
          </p>
          <h2 className="font-display text-3xl font-normal text-[var(--text-primary)]">
            {title}
          </h2>
          <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
            {subtitle}
          </p>
        </div>

        <div className="h-1.5 w-full max-w-sm overflow-hidden rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)]">
          <div className="h-full w-2/5 rounded-full bg-gradient-to-r from-[#242320] via-[#A8441C] to-[#BE5327] animate-sweep" />
        </div>

        <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
          {PIPELINE_STAGES.map((stage, idx) => (
            <span
              key={stage}
              style={{ animationDelay: `${idx * 140}ms` }}
              className="rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3.5 py-1 font-mono text-[11px] uppercase tracking-wider text-[var(--text-secondary)] animate-pulse"
            >
              {stage}
            </span>
          ))}
        </div>

        <div className="grid w-full max-w-2xl gap-3 pt-1 sm:grid-cols-3">
          {[
            "Tree Hash Lock",
            "Sandbox --network=none",
            "Audit Event Stream",
          ].map((label, slot) => (
            <div
              key={label}
              style={{ animationDelay: `${slot * 180}ms` }}
              className="flex h-14 items-center justify-center rounded-[13px] border border-[var(--border-subtle)] bg-[var(--bg-elevated)]/70 px-3 font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)] animate-pulse"
            >
              {label}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
