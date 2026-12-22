import Link from "next/link";
import { ArchitectureDiagram } from "@/components/ArchitectureDiagram";
import { RevealOnScroll } from "@/components/MotionPrimitives";

const HERO_STATS = [
  { label: "LLM Agents", value: "5 Roles", note: "Zero disk or shell tools" },
  { label: "Sandbox Network", value: "--network=none", note: "Optional gVisor runsc" },
  { label: "Approval Gate", value: "SHA-256 Bound", note: "Tree, plan & report hashes" },
];

const AGENT_CARDS = [
  {
    name: "Analyst",
    tag: "Read-Only",
    desc: "Maps languages, frameworks, and entry points strictly from <repo>-framed files.",
  },
  {
    name: "Auditor",
    tag: "Evidence-Only",
    desc: "Surfaces bugs, security flaws, and dead code with exact file paths and trigger proof.",
  },
  {
    name: "Planner",
    tag: "Non-Overlapping",
    desc: "Splits confirmed findings into minimal independent tasks with 3-4 word commits.",
  },
  {
    name: "Engineer",
    tag: "Bounded Edits",
    desc: "Writes targeted fixes and regression tests while blocking unseen or secret files.",
  },
  {
    name: "Reviewer",
    tag: "Skeptical Gate",
    desc: "Audits unified diffs and sandbox logs for regressions or weakened test assertions.",
  },
];

const GUARANTEES = [
  {
    title: "Untrusted Repo Framing",
    detail:
      "Every snippet enters LLM prompts inside escaped <repo> delimiters with zero shell or disk tools.",
  },
  {
    title: "Network-Disabled Sandbox",
    detail:
      "Tests, lint, type checks, and secret scans run in an ephemeral copy with --network=none and --cap-drop=ALL.",
  },
  {
    title: "Hash-Bound Approval",
    detail:
      "Commits and Pull Requests require your explicit approval matching the exact tree, plan, and report hashes.",
  },
  {
    title: "Git Hook Neutralization",
    detail:
      "All Git commands execute with core.hooksPath=/dev/null and GIT_TERMINAL_PROMPT=0 on clean clones.",
  },
  {
    title: "Log Secret Redaction",
    detail:
      "Structured JSON logs automatically scrub API keys, GitHub tokens, Bearer headers, and PEM keys.",
  },
  {
    title: "API & Cost Guardrails",
    detail:
      "Sliding-window rate limits, per-run token/USD budgets, and repository concurrency locks prevent runaway runs.",
  },
];

const BENCHMARKS = [
  {
    id: "off_by_one",
    category: "Bug",
    title: "Pagination Off-By-One",
    detail: "Detects and repairs an inclusive upper-bound slicing defect in pagination.py.",
    baseline: "baseline: failed",
  },
  {
    id: "null_guard",
    category: "Bug",
    title: "Missing None Guard",
    detail: "Prevents AttributeError crashes when optional email inputs are None in profile.py.",
    baseline: "baseline: failed",
  },
  {
    id: "sql_injection",
    category: "Security",
    title: "Parameterized SQL Query",
    detail: "Replaces interpolated SQL strings with bound parameters in store.py.",
    baseline: "baseline: failed",
  },
];

const MARQUEE_ITEMS = [
  "Untrusted <repo> Framing",
  "Network-Disabled Sandbox",
  "core.hooksPath=/dev/null",
  "SHA-256 Tree Approval",
  "gVisor runsc Ready",
  "Secret Log Redaction",
  "5-Agent LangGraph",
  "Bounded Repair Loop",
];

export function LandingSection() {
  return (
    <div className="space-y-14">
      <div className="overflow-hidden rounded-full border border-[var(--border-subtle)] bg-[#242320] py-2.5 text-[#F6EBC8] shadow-[4px_4px_0px_0px_#A8441C]">
        <div className="animate-marquee gap-8 px-4 font-mono text-xs uppercase tracking-[0.15em]">
          {[...MARQUEE_ITEMS, ...MARQUEE_ITEMS].map((item, idx) => (
            <span key={`${item}-${idx}`} className="inline-flex items-center gap-3">
              <span className="h-1.5 w-1.5 rounded-full bg-[#BE5327]" />
              {item}
            </span>
          ))}
        </div>
      </div>

      <section className="panel card-ink-lift border-2 border-[var(--text-primary)] p-7 md:p-10">
        <div className="grid items-center gap-8 lg:grid-cols-[1.15fr_0.85fr]">
          <div className="space-y-5">
            <span className="inline-flex items-center gap-2 rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-3.5 py-1 font-mono text-[11px] uppercase tracking-[0.14em] text-[var(--accent)]">
              Human-Approved Autonomous Repair
            </span>
            <h1 className="font-display text-4xl leading-[1.04] tracking-[-0.03em] text-[var(--text-primary)] sm:text-5xl">
              Fix real defects without trusting unreviewed code.
            </h1>
            <p className="max-w-xl text-base text-[var(--text-secondary)]">
              RepoPilot AI isolates untrusted repositories, verifies fixes inside a
              network-disabled sandbox, runs an independent skeptical review, and opens a
              Pull Request only after you approve the exact diff.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link href="/repos" className="btn-primary px-6 py-3 text-sm">
                Start a New Run
              </Link>
              <Link href="/login" className="btn-secondary px-5 py-3 text-sm">
                Connect GitHub
              </Link>
              <a
                href="#runs"
                className="px-3 py-2 text-sm font-medium text-[var(--accent)] hover:underline"
              >
                View Runs ↓
              </a>
            </div>
          </div>

          <div className="animate-float-slow overflow-hidden rounded-[20px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3 shadow-[6px_6px_0px_0px_#242320]">
            <img
              src="/images/hero-workbench.jpg"
              alt="Editorial illustration of RepoPilot AI code inspection workbench"
              className="h-auto w-full rounded-[14px] object-cover"
            />
          </div>
        </div>

        <div className="mt-8 grid gap-4 border-t border-[var(--border-subtle)] pt-6 sm:grid-cols-3">
          {HERO_STATS.map((stat) => (
            <div
              key={stat.label}
              className="panel-elevated card-lift p-4"
            >
              <p className="font-mono text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
                {stat.label}
              </p>
              <p className="mt-1 font-display text-2xl text-[var(--text-primary)]">
                {stat.value}
              </p>
              <p className="mt-0.5 text-xs text-[var(--text-secondary)]">{stat.note}</p>
            </div>
          ))}
        </div>
      </section>

      <RevealOnScroll>
        <div id="architecture" className="space-y-6 scroll-mt-24">
          <ArchitectureDiagram />

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {AGENT_CARDS.map((agent, idx) => (
              <div key={agent.name} className="panel card-crazy p-5 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] text-[var(--accent)]">
                    0{idx + 1}
                  </span>
                  <span className="rounded-full border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2.5 py-0.5 font-mono text-[10px] uppercase text-[var(--text-secondary)]">
                    {agent.tag}
                  </span>
                </div>
                <h3 className="font-display text-lg font-medium text-[var(--text-primary)]">
                  {agent.name}
                </h3>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  {agent.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </RevealOnScroll>

      <RevealOnScroll delayMs={80}>
        <section id="security" className="space-y-6 scroll-mt-24">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[var(--accent)]">
              Defense In Depth
            </p>
            <h2 className="mt-1 text-2xl md:text-3xl font-normal text-[var(--text-primary)]">
              Six deterministic boundaries around untrusted code
            </h2>
          </div>

          <div className="grid items-start gap-6 lg:grid-cols-[0.7fr_1.3fr]">
            <div className="panel card-ink-lift overflow-hidden p-4">
              <img
                src="/images/sandbox-shield.jpg"
                alt="Editorial illustration of RepoPilot AI sandbox container and hash lock"
                className="h-auto w-full rounded-[14px] object-cover"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              {GUARANTEES.map((item) => (
                <div key={item.title} className="panel card-crazy p-5">
                  <h3 className="font-display text-lg font-medium text-[var(--text-primary)]">
                    {item.title}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-[var(--text-secondary)]">
                    {item.detail}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>
      </RevealOnScroll>

      <RevealOnScroll delayMs={100}>
        <section id="benchmarks" className="space-y-6 scroll-mt-24">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-[var(--accent)]">
                Defect Benchmarks
              </p>
              <h2 className="mt-1 text-2xl md:text-3xl font-normal text-[var(--text-primary)]">
                Honest baseline evidence on reproducible defect fixtures
              </h2>
            </div>
            <span className="font-mono text-xs text-[var(--text-muted)]">
              python -m benchmarks.score
            </span>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            {BENCHMARKS.map((bench) => (
              <div key={bench.id} className="panel card-crazy p-5 space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-full border border-[#A8441C]/35 bg-[#A8441C]/10 px-2.5 py-0.5 font-mono text-[10px] uppercase text-[#A8441C]">
                    {bench.category}
                  </span>
                  <span className="font-mono text-[11px] text-[var(--text-muted)]">
                    {bench.baseline}
                  </span>
                </div>
                <h3 className="font-display text-lg font-medium text-[var(--text-primary)]">
                  {bench.title}
                </h3>
                <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                  {bench.detail}
                </p>
              </div>
            ))}
          </div>
        </section>
      </RevealOnScroll>
    </div>
  );
}
