import Link from "next/link";
import { statusBadgeClasses } from "@/lib/theme";
import type { RunSummary } from "@/lib/types";

export function RunList({ runs }: { runs: RunSummary[] }) {
  return (
    <div className="panel overflow-hidden">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-800 bg-[#0e1420] text-xs uppercase text-slate-400">
          <tr>
            <th className="px-4 py-3">Run</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Branch / PR</th>
            <th className="px-4 py-3">Updated</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/70">
          {runs.map((run) => (
            <tr key={run.id} className="hover:bg-slate-800/30">
              <td className="px-4 py-3 font-mono text-xs text-blue-400">
                <Link href={`/runs/${run.id}`} className="hover:underline">
                  {run.id.slice(0, 12)}
                </Link>
              </td>
              <td className="px-4 py-3">
                <span
                  className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(
                    run.status
                  )}`}
                >
                  {run.status}
                </span>
              </td>
              <td className="px-4 py-3 text-xs text-slate-300">
                {run.pr_url ? (
                  <a
                    href={run.pr_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-emerald-400 hover:underline"
                  >
                    PR #{run.pr_number}
                  </a>
                ) : (
                  run.branch_name || "—"
                )}
              </td>
              <td className="px-4 py-3 text-xs text-slate-400">
                {new Date(run.updated_at).toLocaleString()}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
