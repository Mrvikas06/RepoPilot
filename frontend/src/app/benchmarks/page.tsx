import Link from "next/link";

const BENCHMARK_CASES = [
  {
    id: "off_by_one",
    category: "Bug",
    file: "benchmarks/repos/off_by_one/pagination.py",
    defect: "end = start + page_size + 1",
    fix: "end = start + page_size",
    baseline: "failed (exit 1)",
    command: "pytest -q",
  },
  {
    id: "null_guard",
    category: "Bug",
    file: "benchmarks/repos/null_guard/profile.py",
    defect: "return raw_email.strip().lower()",
    fix: "if not raw_email: return ''",
    baseline: "failed (exit 1)",
    command: "pytest -q",
  },
  {
    id: "sql_injection",
    category: "Security",
    file: "benchmarks/repos/sql_injection/store.py",
    defect: "f\"... WHERE username = '{username}'\"",
    fix: "conn.execute('... WHERE username = ?', (username,))",
    baseline: "failed (exit 1)",
    command: "pytest -q",
  },
];

export default function BenchmarksPage() {
  return (
    <div className="space-y-10">
      <section className="panel border-2 border-[var(--text-primary)] p-8 space-y-4">
        <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[var(--accent)]">
          Defect Benchmarks
        </p>
        <h1 className="font-display text-4xl font-normal text-[var(--text-primary)]">
          Reproducible defect fixtures & baseline scoring
        </h1>
        <p className="max-w-3xl text-sm text-[var(--text-secondary)]">
          Each benchmark repository lives under{" "}
          <code className="rounded bg-[var(--bg-elevated)] px-1.5 py-0.5 text-xs">
            benchmarks/repos/
          </code>{" "}
          and runs inside an isolated temporary copy via{" "}
          <code className="rounded bg-[var(--bg-elevated)] px-1.5 py-0.5 text-xs">
            python -m benchmarks.score
          </code>
          .
        </p>
        <div className="flex flex-wrap gap-3 pt-1">
          <Link href="/repos" className="btn-primary px-5 py-2.5 text-xs">
            Run Against Your Repo
          </Link>
          <Link href="/architecture" className="btn-secondary px-4 py-2.5 text-xs">
            View Pipeline
          </Link>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-3">
        {BENCHMARK_CASES.map((item) => (
          <article key={item.id} className="panel card-crazy p-6 space-y-4">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded-full border border-[#A8441C]/40 bg-[#A8441C]/10 px-2.5 py-0.5 font-mono text-[11px] uppercase text-[#A8441C]">
                {item.category}
              </span>
              <span className="font-mono text-xs text-[var(--text-muted)]">
                {item.baseline}
              </span>
            </div>

            <div>
              <h2 className="font-display text-2xl text-[var(--text-primary)]">
                {item.id}
              </h2>
              <p className="mt-1 font-mono text-[11px] text-[var(--text-muted)]">
                {item.file}
              </p>
            </div>

            <div className="space-y-2 rounded-[12px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 font-mono text-xs">
              <div className="text-red-900">- {item.defect}</div>
              <div className="text-emerald-900">+ {item.fix}</div>
            </div>

            <div className="font-mono text-[11px] text-[var(--text-secondary)]">
              Check: {item.command}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
