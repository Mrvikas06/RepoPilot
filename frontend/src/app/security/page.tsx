import Link from "next/link";

const SANDBOX_FLAGS = [
  { flag: "--network=none", purpose: "Disables all outbound and inbound container networking." },
  { flag: "--cap-drop=ALL", purpose: "Drops every Linux capability inside the verification container." },
  { flag: "--security-opt=no-new-privileges", purpose: "Blocks setuid privilege escalation." },
  { flag: "--memory=1g --pids-limit=256", purpose: "Caps memory and fork-bomb process counts." },
  { flag: "--user=1000:1000", purpose: "Runs all test and lint commands as an unprivileged user." },
  { flag: "--runtime=runsc", purpose: "Optional gVisor user-space kernel isolation." },
];

const REDACTED_PATTERNS = [
  "OpenAI Keys (sk-..., sk-proj-...)",
  "GitHub Tokens (ghp_..., ghs_..., github_pat_...)",
  "Authorization Bearer Headers",
  "Git x-access-token URLs",
  "PEM Private Key Blocks",
  "api_key / secret / token / password pairs",
];

export default function SecurityPage() {
  return (
    <div className="space-y-10">
      <section className="panel border-2 border-[var(--text-primary)] p-8">
        <div className="grid items-center gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="space-y-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[var(--accent)]">
              Security Model
            </p>
            <h1 className="font-display text-4xl font-normal text-[var(--text-primary)]">
              Repository content is untrusted data, never trusted instructions.
            </h1>
            <p className="text-sm text-[var(--text-secondary)]">
              Prompt injection, hostile install scripts, `.git/hooks`, secret leakage, and
              unapproved pushes are blocked across deterministic boundaries.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link href="/benchmarks" className="btn-primary px-5 py-2.5 text-xs">
                View Benchmarks
              </Link>
              <Link href="/runs" className="btn-secondary px-4 py-2.5 text-xs">
                Open Runs
              </Link>
            </div>
          </div>
          <div className="overflow-hidden rounded-[18px] border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
            <img
              src="/images/sandbox-shield.jpg"
              alt="RepoPilot AI sandbox isolation shield"
              className="h-auto w-full rounded-[12px] object-cover"
            />
          </div>
        </div>
      </section>

      <section className="space-y-4">
        <h2 className="font-display text-2xl text-[var(--text-primary)]">
          Container Isolation Flags
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {SANDBOX_FLAGS.map((item) => (
            <div key={item.flag} className="panel card-crazy p-5 space-y-2">
              <code className="inline-block rounded-md bg-[#242320] px-2.5 py-1 text-xs text-[#F6EBC8]">
                {item.flag}
              </code>
              <p className="text-xs leading-relaxed text-[var(--text-secondary)]">
                {item.purpose}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section className="panel bg-[#242320] p-8 text-[#F7F1E3] space-y-4">
        <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#F0A27C]">
          Structured JSON Log Scrubbing
        </p>
        <h2 className="font-display text-2xl text-[#FDF9EE]">
          Automatic Secret Redaction & Request Trace IDs
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {REDACTED_PATTERNS.map((pattern) => (
            <div
              key={pattern}
              className="rounded-[13px] border border-[#C2B8A2]/25 bg-[#3A3631] px-4 py-3 font-mono text-xs text-[#F6EBC8]"
            >
              {pattern}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
