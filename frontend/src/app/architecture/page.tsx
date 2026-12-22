import Link from "next/link";
import { ArchitectureDiagram } from "@/components/ArchitectureDiagram";

const STATE_TRANSITIONS = [
  { from: "analyze", to: "plan", rule: "Requires confirmed findings with code evidence." },
  { from: "plan", to: "implement", rule: "Enforces non-overlapping files and 3-4 word commits." },
  { from: "implement", to: "check", rule: "Blocks unseen files, .git/, and secret paths." },
  { from: "check", to: "package", rule: "Runs tests, lint, types, and secret scan in sandbox." },
  { from: "package", to: "approval", rule: "Pauses graph with SHA-256 tree, plan, and report hashes." },
  { from: "approval", to: "deliver", rule: "Commits grouped files and opens PR only on exact match." },
];

export default function ArchitecturePage() {
  return (
    <div className="space-y-10">
      <div className="panel border-2 border-[var(--text-primary)] p-8">
        <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[var(--accent)]">
          System Architecture
        </p>
        <h1 className="mt-2 font-display text-4xl font-normal text-[var(--text-primary)]">
          Separation of LLM reasoning and deterministic execution
        </h1>
        <p className="mt-3 max-w-3xl text-sm text-[var(--text-secondary)]">
          RepoPilot AI splits every run into typed Pydantic agent steps and deterministic
          infrastructure gates. No LLM ever touches disk, shell, or Git credentials.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link href="/repos" className="btn-primary px-5 py-2.5 text-xs">
            Launch Run
          </Link>
          <Link href="/security" className="btn-secondary px-4 py-2.5 text-xs">
            Inspect Security Model
          </Link>
        </div>
      </div>

      <ArchitectureDiagram />

      <section className="space-y-4">
        <h2 className="font-display text-2xl text-[var(--text-primary)]">
          LangGraph State Transitions
        </h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {STATE_TRANSITIONS.map((edge, idx) => (
            <div key={edge.from} className="panel card-crazy p-5 space-y-2">
              <div className="flex items-center justify-between font-mono text-xs">
                <span className="text-[var(--accent)]">0{idx + 1}</span>
                <span className="rounded-full bg-[var(--bg-elevated)] px-2.5 py-0.5 text-[var(--text-primary)]">
                  {edge.from} → {edge.to}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                {edge.rule}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
