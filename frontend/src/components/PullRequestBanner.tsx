interface PullRequestBannerProps {
  prUrl: string;
  prNumber: number | null;
  branchName: string;
}

export function PullRequestBanner({
  prUrl,
  prNumber,
  branchName,
}: PullRequestBannerProps) {
  if (!prUrl) return null;

  return (
    <section className="panel border-emerald-500/30 bg-emerald-500/10 p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-300">
            Pull Request Opened{prNumber ? ` #${prNumber}` : ""}
          </p>
          {branchName && (
            <p className="text-xs text-[var(--text-secondary)]">
              Branch:{" "}
              <span className="font-mono text-[var(--text-primary)]">
                {branchName}
              </span>
            </p>
          )}
        </div>

        <a
          href={prUrl}
          target="_blank"
          rel="noreferrer"
          className="rounded-md bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-500"
        >
          View Pull Request
        </a>
      </div>
    </section>
  );
}
