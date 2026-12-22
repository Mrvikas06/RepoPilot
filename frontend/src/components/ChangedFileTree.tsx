import type { ParsedFileDiff } from "@/lib/diff";

interface ChangedFileTreeProps {
  files: ParsedFileDiff[];
  selectedPath: string | null;
  onSelect: (path: string) => void;
}

export function ChangedFileTree({
  files,
  selectedPath,
  onSelect,
}: ChangedFileTreeProps) {
  return (
    <aside className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-[var(--text-secondary)]">
          Changed Files
        </h2>
        <span className="text-xs text-[var(--text-muted)]">{files.length}</span>
      </div>

      {files.length === 0 ? (
        <p className="text-xs text-[var(--text-muted)]">No file changes.</p>
      ) : (
        <ul className="space-y-1">
          {files.map((file) => {
            const active = file.path === selectedPath;
            return (
              <li key={file.path}>
                <button
                  type="button"
                  onClick={() => onSelect(file.path)}
                  className={`flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-1.5 text-left text-xs transition ${
                    active
                      ? "bg-[var(--accent)]/15 text-[var(--text-primary)] ring-1 ring-[var(--accent)]/40"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg-elevated)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  <span className="truncate font-mono">{file.path}</span>
                  <span className="shrink-0 font-mono text-[11px]">
                    <span className="font-medium text-emerald-800">+{file.additions}</span>{" "}
                    <span className="font-medium text-red-800">-{file.deletions}</span>
                  </span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </aside>
  );
}
