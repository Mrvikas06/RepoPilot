export interface SplitDiffRow {
  oldLine: number | null;
  newLine: number | null;
  oldText: string;
  newText: string;
  type: "context" | "add" | "remove" | "change" | "hunk";
}

export interface ParsedFileDiff {
  path: string;
  additions: number;
  deletions: number;
  rows: SplitDiffRow[];
}

const HUNK_HEADER = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@(.*)$/;

export function parseUnifiedDiff(diffText: string): ParsedFileDiff[] {
  if (!diffText.trim()) return [];

  const lines = diffText.split(/\r?\n/);
  const files: ParsedFileDiff[] = [];
  let current: ParsedFileDiff | null = null;
  let oldLine = 0;
  let newLine = 0;

  let pendingRemovals: { line: number; text: string }[] = [];

  const flushRemovals = () => {
    if (!current) return;
    for (const rem of pendingRemovals) {
      current.rows.push({
        oldLine: rem.line,
        newLine: null,
        oldText: rem.text,
        newText: "",
        type: "remove",
      });
    }
    pendingRemovals = [];
  };

  for (const line of lines) {
    if (line.startsWith("diff --git ")) {
      flushRemovals();
      const match = /^diff --git a\/(.+?) b\/(.+)$/.exec(line);
      const path = match ? match[2] : line.slice("diff --git ".length);
      current = { path, additions: 0, deletions: 0, rows: [] };
      files.push(current);
      continue;
    }

    if (!current) {
      if (line.startsWith("+++ b/")) {
        current = {
          path: line.slice("+++ b/".length),
          additions: 0,
          deletions: 0,
          rows: [],
        };
        files.push(current);
      }
      continue;
    }

    if (
      line.startsWith("index ") ||
      line.startsWith("--- ") ||
      line.startsWith("+++ ") ||
      line.startsWith("new file mode") ||
      line.startsWith("deleted file mode")
    ) {
      if (line.startsWith("+++ b/")) {
        current.path = line.slice("+++ b/".length);
      }
      continue;
    }

    const hunk = HUNK_HEADER.exec(line);
    if (hunk) {
      flushRemovals();
      oldLine = Number(hunk[1]);
      newLine = Number(hunk[2]);
      current.rows.push({
        oldLine: null,
        newLine: null,
        oldText: line,
        newText: line,
        type: "hunk",
      });
      continue;
    }

    if (line.startsWith("-")) {
      current.deletions += 1;
      pendingRemovals.push({ line: oldLine, text: line.slice(1) });
      oldLine += 1;
    } else if (line.startsWith("+")) {
      current.additions += 1;
      if (pendingRemovals.length > 0) {
        const rem = pendingRemovals.shift()!;
        current.rows.push({
          oldLine: rem.line,
          newLine,
          oldText: rem.text,
          newText: line.slice(1),
          type: "change",
        });
      } else {
        current.rows.push({
          oldLine: null,
          newLine,
          oldText: "",
          newText: line.slice(1),
          type: "add",
        });
      }
      newLine += 1;
    } else if (line.startsWith(" ")) {
      flushRemovals();
      current.rows.push({
        oldLine,
        newLine,
        oldText: line.slice(1),
        newText: line.slice(1),
        type: "context",
      });
      oldLine += 1;
      newLine += 1;
    }
  }

  flushRemovals();
  return files;
}
