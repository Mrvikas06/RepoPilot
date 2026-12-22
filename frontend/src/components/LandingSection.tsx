import Link from "next/link";
import { ArchitectureDiagram } from "@/components/ArchitectureDiagram";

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
];

export function LandingSection() {
  return (
    <div className="space-y-8">
      <section className="panel border-2 border-[var(--text-primary)] p-7 md:p-10">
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

          <div className="overflow-hidden rounded-[20px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
            <img
              src="/images/hero-workbench.jpg"
              alt="Editorial illustration of RepoPilot AI code inspection workbench"
              className="h-auto w-full rounded-[14px] object-cover"
            />
          </div>
        </div>
      </section>

      <ArchitectureDiagram />

      <section className="grid items-center gap-6 lg:grid-cols-[0.75fr_1.25fr]">
        <div className="panel overflow-hidden p-4">
          <img
            src="/images/sandbox-shield.jpg"
            alt="Editorial illustration of RepoPilot AI sandbox container and hash lock"
            className="h-auto w-full rounded-[14px] object-cover"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-1">
          {GUARANTEES.map((item) => (
            <div key={item.title} className="panel p-5">
              <h3 className="font-display text-lg font-medium text-[var(--text-primary)]">
                {item.title}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                {item.detail}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
