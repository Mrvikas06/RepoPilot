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

const THREAT_BOUNDARIES = [
  {
    title: "Untrusted Prompt Framing",
    body: "Repository files are wrapped in escaped <repo> delimiters with a strict untrusted-data preamble. Agents output typed Pydantic schemas only and have zero disk, shell, or Git execution tools.",
  },
  {
    title: "Filesystem & Hook Protection",
    body: "Every Git invocation runs with core.hooksPath=/dev/null and GIT_TERMINAL_PROMPT=0 on a clean clone. Path traversal, outside symlinks, .git/ writes, and .env or key files are rejected.",
  },
  {
    title: "Hash-Bound Human Approval",
    body: "No commit or branch push runs until you approve the exact SHA-256 base commit, Git tree hash, commit plan hash, and verification report hash. Default branch pushes are always refused.",
  },
];

export default function SecurityPage() {
  return (
    <div className="space-y-10">
      <section className="panel border-2 border-[var(--text-primary)] p-8 md:p-10">
        <div className="grid items-center gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div className="space-y-5">
            <h1 className="font-display text-4xl sm:text-5xl font-normal leading-[1.04] tracking-[-0.025em] text-[var(--text-primary)]">
              Security <span className="italic text-[var(--accent)]">boundaries</span>{" "}
              around untrusted code.
            </h1>
            <p className="max-w-xl text-base leading-relaxed text-[var(--text-secondary)]">
              RepoPilot treats every analyzed repository, build script, and test suite as
              untrusted input. Prompt injection, hostile install hooks, secret leakage,
              and unapproved pushes are stopped by deterministic checks before any code
              is committed.
            </p>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link href="/benchmarks" className="btn-primary px-5 py-2.5 text-xs">
                View Benchmarks
              </Link>
              <Link href="/architecture" className="btn-secondary px-4 py-2.5 text-xs">
                View Architecture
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

      <section className="grid gap-5 md:grid-cols-3">
        {THREAT_BOUNDARIES.map((item, idx) => (
          <article key={item.title} className="panel card-crazy p-6 space-y-3">
            <span className="font-mono text-xs font-semibold text-[var(--accent)]">
              0{idx + 1}
            </span>
            <h2 className="font-display text-2xl font-normal text-[var(--text-primary)]">
              {item.title}
            </h2>
            <p className="text-sm leading-relaxed text-[var(--text-secondary)]">
              {item.body}
            </p>
          </article>
        ))}
      </section>

      <section className="space-y-4">
        <h2 className="font-display text-3xl font-normal text-[var(--text-primary)]">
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
        <h2 className="font-display text-2xl text-[#FDF9EE]">
          Automatic Secret Redaction & Request Trace IDs
        </h2>
        <p className="max-w-2xl text-sm text-[#C2B8A2]">
          Structured JSON logs scrub credentials before serialization and attach an
          X-Request-ID trace identifier across every HTTP request and error response.
        </p>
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
