import Link from "next/link";
import { statusBadgeClasses } from "@/lib/theme";
import type { RunSummary } from "@/lib/types";

export function RunList({ runs }: { runs: RunSummary[] }) {
  return (
    <div className="panel overflow-hidden">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-elevated)] font-mono text-[11px] uppercase tracking-wider text-[var(--text-secondary)]">
          <tr>
            <th className="px-5 py-3.5">Run</th>
            <th className="px-5 py-3.5">Status</th>
            <th className="px-5 py-3.5">Branch / PR</th>
            <th className="px-5 py-3.5">Updated</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--border-subtle)]/60">
          {runs.map((run) => (
            <tr key={run.id} className="transition hover:bg-[var(--bg-elevated)]/60">
              <td className="px-5 py-3.5 font-mono text-xs font-medium text-[var(--accent)]">
                <Link href={`/runs/${run.id}`} className="hover:underline">
                  {run.id.slice(0, 12)}
                </Link>
              </td>
              <td className="px-5 py-3.5">
                <span
                  className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(
                    run.status
                  )}`}
                >
                  {run.status}
                </span>
              </td>
              <td className="px-5 py-3.5 text-xs text-[var(--text-secondary)]">
                {run.pr_url ? (
                  <a
                    href={run.pr_url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-[var(--accent)] hover:underline"
                  >
                    PR #{run.pr_number}
                  </a>
                ) : (
                  run.branch_name || "—"
                )}
              </td>
              <td className="px-5 py-3.5 text-xs text-[var(--text-muted)]">
                {new Date(run.updated_at).toLocaleString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
