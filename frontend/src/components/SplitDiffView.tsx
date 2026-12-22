import type { ParsedFileDiff } from "@/lib/diff";
import { EmptyState } from "@/components/EmptyState";

interface SplitDiffViewProps {
  file: ParsedFileDiff | null;
}

export function SplitDiffView({ file }: SplitDiffViewProps) {
  if (!file) {
    return (
      <EmptyState
        title="No file selected"
        description="Select a changed file from the tree to inspect the split diff."
      />
    );
  }

  return (
    <section className="panel overflow-hidden">
      <header className="flex items-center justify-between border-b border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-4 py-2.5">
        <span className="font-mono text-xs font-medium text-[var(--text-primary)]">
          {file.path}
        </span>
        <span className="font-mono text-xs">
          <span className="font-medium text-emerald-800">+{file.additions}</span>{" "}
          <span className="font-medium text-red-800">-{file.deletions}</span>
        </span>
      </header>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse font-mono text-xs">
          <tbody>
            {file.rows.map((row, idx) => {
              if (row.type === "hunk") {
                return (
                  <tr
                    key={idx}
                    className="bg-[var(--bg-elevated)] text-[var(--text-primary)] border-y border-[var(--border-subtle)]"
                  >
                    <td colSpan={4} className="px-3 py-1">
                      {row.oldText}
                    </td>
                  </tr>
                );
              }

              const leftBg =
                row.type === "remove" || row.type === "change"
                  ? "bg-red-500/15 text-red-950"
                  : "text-[var(--text-secondary)]";
              const rightBg =
                row.type === "add" || row.type === "change"
                  ? "bg-emerald-500/15 text-emerald-950"
                  : "text-[var(--text-secondary)]";

              return (
                <tr
                  key={idx}
                  className="border-b border-[var(--border-subtle)]/40 align-top"
                >
                  <td className="w-10 select-none border-r border-[var(--border-subtle)] px-2 py-0.5 text-right text-[var(--text-muted)]">
                    {row.oldLine ?? ""}
                  </td>
                  <td
                    className={`w-1/2 whitespace-pre-wrap break-all border-r border-[var(--border-subtle)] px-3 py-0.5 ${leftBg}`}
                  >
                    {row.oldText}
                  </td>
                  <td className="w-10 select-none border-r border-[var(--border-subtle)] px-2 py-0.5 text-right text-[var(--text-muted)]">
                    {row.newLine ?? ""}
                  </td>
                  <td
                    className={`w-1/2 whitespace-pre-wrap break-all px-3 py-0.5 ${rightBg}`}
                  >
                    {row.newText}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
