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
    <section className="panel border-2 border-[#242320] bg-[#EFE7D6] p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-0.5">
          <p className="font-mono text-xs font-semibold uppercase tracking-wider text-[#A8441C]">
            Pull Request Opened{prNumber ? ` #${prNumber}` : ""}
          </p>
          {branchName && (
            <p className="text-xs text-[var(--text-secondary)]">
              Branch:{" "}
              <span className="font-mono font-medium text-[var(--text-primary)]">
                {branchName}
              </span>
            </p>
          )}
        </div>

        <a
          href={prUrl}
          target="_blank"
          rel="noreferrer"
          className="btn-primary px-4 py-2 text-xs"
        >
          View Pull Request
        </a>
      </div>
    </section>
  );
}
