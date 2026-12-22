import Link from "next/link";

export function Footer() {
  return (
    <footer className="relative z-10 mt-12 border-t-2 border-[#242320] bg-[#242320] text-[#F7F1E3]">
      <div className="mx-auto max-w-[1480px] px-6 lg:px-10 py-14">
        <div className="grid gap-10 sm:grid-cols-2 lg:grid-cols-4">
          {/* Brand & Overview */}
          <div className="space-y-4">
            <div className="flex items-center gap-3">
              <span className="flex h-9 w-9 items-center justify-center rounded-[10px] border border-[#F6EBC8]/40 bg-[#A8441C] font-display text-sm font-medium text-[#FDF9EE]">
                RP
              </span>
              <span className="font-display text-xl text-[#F6EBC8]">
                RepoPilot AI
              </span>
            </div>
            <p className="text-xs leading-relaxed text-[#C2B8A2]">
              Automated engineering assistant that analyzes untrusted repositories,
              verifies patches inside a network-disabled sandbox, and opens a Pull
              Request only after explicit human approval of the exact diff.
            </p>
            <p className="font-mono text-[11px] uppercase tracking-wider text-[#F0A27C]">
              Zero Unapproved Commits · Deterministic Gates
            </p>
          </div>

          {/* Navigation */}
          <div className="space-y-3">
            <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#F6EBC8]">
              Platform
            </h3>
            <ul className="space-y-2 text-xs text-[#C2B8A2]">
              <li>
                <Link href="/" className="transition-colors hover:text-[#F6EBC8]">
                  Overview
                </Link>
              </li>
              <li>
                <Link href="/architecture" className="transition-colors hover:text-[#F6EBC8]">
                  Pipeline Architecture
                </Link>
              </li>
              <li>
                <Link href="/security" className="transition-colors hover:text-[#F6EBC8]">
                  Security & Sandbox Model
                </Link>
              </li>
              <li>
                <Link href="/benchmarks" className="transition-colors hover:text-[#F6EBC8]">
                  Defect Benchmarks
                </Link>
              </li>
              <li>
                <Link href="/runs" className="transition-colors hover:text-[#F6EBC8]">
                  Execution Runs
                </Link>
              </li>
              <li>
                <Link href="/repos" className="transition-colors hover:text-[#F6EBC8]">
                  Authorized Repositories
                </Link>
              </li>
            </ul>
          </div>

          {/* Contact & Support */}
          <div className="space-y-3">
            <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#F6EBC8]">
              Contact & Support
            </h3>
            <ul className="space-y-2.5 text-xs text-[#C2B8A2]">
              <li>
                <span className="block text-[11px] uppercase tracking-wider text-[#A39B8C]">
                  Support Email
                </span>
                <a
                  href="mailto:vikaskrsingh2106@gmail.com"
                  className="font-mono text-[#F6EBC8] underline-offset-4 hover:text-[#F0A27C] hover:underline"
                >
                  vikaskrsingh2106@gmail.com
                </a>
              </li>
              <li>
                <span className="block text-[11px] uppercase tracking-wider text-[#A39B8C]">
                  Maintainer
                </span>
                <span className="text-[#FDF9EE]">Vikas Kumar Singh</span>
              </li>
              <li>
                <span className="block text-[11px] uppercase tracking-wider text-[#A39B8C]">
                  Source & Issue Tracker
                </span>
                <a
                  href="https://github.com/Mrvikas06/RepoPilot/issues"
                  target="_blank"
                  rel="noreferrer"
                  className="text-[#F6EBC8] underline-offset-4 hover:text-[#F0A27C] hover:underline"
                >
                  github.com/Mrvikas06/RepoPilot/issues
                </a>
              </li>
            </ul>
          </div>

          {/* Architecture & Guarantees */}
          <div className="space-y-3">
            <h3 className="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#F6EBC8]">
              Technical Stack
            </h3>
            <ul className="space-y-2 font-mono text-[11px] text-[#C2B8A2]">
              <li>FastAPI · LangGraph · SQLAlchemy</li>
              <li>PostgreSQL · Alembic · GitHub App</li>
              <li>Next.js · TypeScript · Tailwind CSS</li>
              <li>Docker --network=none · gVisor runsc</li>
              <li>SHA-256 Tree, Plan & Report Binding</li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-wrap items-center justify-between gap-4 border-t border-[#C2B8A2]/20 pt-6 text-xs text-[#A39B8C]">
          <span>© 2026 RepoPilot AI · Built by Vikas Kumar Singh</span>
          <div className="flex items-center gap-5">
            <a
              href="mailto:vikaskrsingh2106@gmail.com"
              className="hover:text-[#F6EBC8] transition-colors"
            >
              Email Support
            </a>
            <a
              href="https://github.com/Mrvikas06/RepoPilot"
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#F6EBC8] transition-colors"
            >
              GitHub Repository
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
