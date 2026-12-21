import type { CommitGroup } from "@/lib/types";

interface CommitPlanPreviewProps {
  commits: CommitGroup[];
  treeHash: string;
  planHash: string;
}

export function CommitPlanPreview({
  commits,
  treeHash,
  planHash,
}: CommitPlanPreviewProps) {
  return (
    <section className="panel p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Commit Plan Preview
        </h2>
        <div className="flex items-center gap-3 font-mono text-[11px] text-[var(--text-muted)]">
          <span>tree: {treeHash.slice(0, 10)}</span>
          <span>plan: {planHash.slice(0, 10)}</span>
        </div>
      </div>

      {commits.length === 0 ? (
        <p className="text-sm text-[var(--text-muted)]">
          No commits in this plan.
        </p>
      ) : (
        <ol className="space-y-2.5">
          {commits.map((commit, idx) => (
            <li
              key={`${commit.message}-${idx}`}
              className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3"
            >
              <div className="flex items-center gap-2">
                <span className="inline-flex h-5 w-5 items-center justify-center rounded-full bg-[var(--accent)]/15 font-mono text-[11px] text-[var(--accent)]">
                  {idx + 1}
                </span>
                <span className="text-xs font-medium text-[var(--text-primary)]">
                  {commit.message}
                </span>
              </div>
              <ul className="mt-2 flex flex-wrap gap-1.5 pl-7">
                {commit.files.map((file) => (
                  <li
                    key={file}
                    className="rounded bg-[var(--bg-canvas)] px-2 py-0.5 font-mono text-[11px] text-[var(--text-secondary)]"
                  >
                    {file}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
