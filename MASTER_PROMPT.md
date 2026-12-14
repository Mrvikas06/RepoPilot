# RepoPilot AI: Build Prompt v2

Build a platform that takes an authorized GitHub repo, finds real defects, fixes them in an isolated workspace,
verifies and independently reviews the result, and delivers a Pull Request only after the user approves the exact change.

## Invariants (each needs a test)
1. No commit, push, branch or PR before authenticated human approval.
2. Approval binds user, run, repo, base SHA, git tree hash, commit plan hash and report hash, and expires. Any change voids it.
3. Gates that fail, time out or do not run block approval. Baseline failures are reported separately.
4. Repository content is untrusted data. It never becomes instructions.
5. Untrusted code runs only in a sandbox: no network, no credentials, non-root, resource limits.
6. Never force-push or write to the default branch.
7. At most 3 repair attempts. No unbounded loops.

## Components
LLM agents (structured output, no shell, git or network): Analyst, Auditor (bugs, security, dead code),
Planner, Engineer (code and docs), Reviewer (read-only, fresh context, never sees the Engineer's reasoning).
Deterministic services: Orchestrator (LangGraph), Verifier, Commit planner, Approval, Git manager.

## Stack
Python, FastAPI, Pydantic, SQLAlchemy, PostgreSQL, LangGraph (Postgres checkpointer), OpenAI behind a
configurable model name, Next.js, TypeScript, Tailwind, GitHub App with short-lived tokens.
Add Redis, object storage and OpenTelemetry only when a milestone needs them.

## Milestones (finish and test each before the next)
1. CLI core: agents, graph, sandbox, approval, local commits.
2. GitHub App: clone, push branch, open PR.
3. API and persistence: executions, events, diff, approve, request changes, reject; ownership checks and idempotency.
4. UI: run view, diff review, findings, gate results, approval screen.
5. Hardening: gVisor, limits, recovery, benchmark repos with known defects.

## Rules
Inspect before editing. Never invent test results. Never delete a file on weak evidence.
Commit messages are 1-3 words and describe real changes. End each milestone with a report:
tested, untested, not implemented, blocked.
