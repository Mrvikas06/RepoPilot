# RepoPilot AI

**RepoPilot AI** is an isolated engineering assistant that analyzes an authorized GitHub repository, identifies confirmed defects, implements targeted fixes, verifies every change inside a network-disabled sandbox, runs an independent review, and opens a Pull Request only after explicit human approval of the exact diff.

> **Core invariant:** Repository content is untrusted data, and no code is committed or pushed without human approval matching the exact reviewed Git tree hash, commit plan hash, and verification report hash.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Interface Screenshots](#interface-screenshots)
- [Pipeline Agents and Deterministic Gates](#pipeline-agents-and-deterministic-gates)
- [Security Boundaries](#security-boundaries)
- [Tech Stack](#tech-stack)
- [Repository Layout](#repository-layout)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Verification and Benchmarks](#verification-and-benchmarks)
- [Documentation](#documentation)
- [Support](#support)

---

## Architecture Overview

RepoPilot separates LLM reasoning from deterministic execution. The five LLM agents operate strictly on structured text payloads and return typed Pydantic schemas; they have zero direct access to disk, shell, or Git credentials.

```mermaid
flowchart LR
  Repo["Untrusted Repository"] --> Analyst["01 Analyst"]
  Analyst --> Auditor["02 Auditor"]
  Auditor --> Planner["03 Planner"]
  Planner --> Engineer["04 Engineer"]
  Engineer --> Sandbox["05 Sandbox Gates (--network=none)"]
  Sandbox --> Reviewer["06 Reviewer"]
  Reviewer -- "critical issue (bounded)" --> Engineer
  Reviewer --> Approval["07 Hash-Bound Human Approval"]
  Approval --> PR["08 GitHub Pull Request"]
```

---

## Interface Screenshots

### Startup Loading Screen
![Startup Loading Screen](screenshots/splash.png)

### Overview and Landing Workbench
![Overview](screenshots/overview.png)

### System Architecture and 8-Stage Flow Diagram
![Architecture](screenshots/architecture.png)

### Security Model and Isolation Flags
![Security](screenshots/security.png)

### Defect Benchmarks
![Benchmarks](screenshots/benchmarks.png)

### GitHub OAuth Sign-In
![Login](screenshots/login.png)

---

## Pipeline Agents and Deterministic Gates

| Stage | Component | Responsibility | Enforcement |
| :--- | :--- | :--- | :--- |
| 01 | `repopilot/agents/analyst.py` | Maps languages, frameworks, and entry points | Reads `<repo>`-wrapped UTF-8 files only |
| 02 | `repopilot/agents/auditor.py` | Finds bugs, security flaws, and dead code | Drops unconfirmed or duplicate findings |
| 03 | `repopilot/agents/planner.py` | Splits findings into minimal independent tasks | Rejects overlapping files and >4-word commits |
| 04 | `repopilot/agents/engineer.py` | Produces full file edits and regression tests | Blocks unseen files, `.git/`, and secret paths |
| 05 | `repopilot/verify/runner.py` | Runs tests, lint, types, and secret scans | Isolated copy with `--network=none` and `--cap-drop=ALL` |
| 06 | `repopilot/agents/reviewer.py` | Audits unified diff and gate logs | Critical issues block approval and trigger repair |
| 07 | `repopilot/approval/gate.py` | Pauses graph for human diff inspection | Validates `base`, `tree`, `plan_hash`, `report_hash` |
| 08 | `repopilot/github/pr.py` | Creates feature branch and opens Pull Request | Refuses default branch pushes; no force-push |

---

## Security Boundaries

- **Prompt injection framing**: Repository text enters LLM prompts inside escaped `<repo>...</repo>` delimiters via `wrap_untrusted_payload` with an explicit untrusted-data preamble.
- **Git hook neutralization**: Every Git command runs via `run_git` with `-c core.hooksPath=/dev/null` and `GIT_TERMINAL_PROMPT=0` on a clean working tree.
- **Path and secret protection**: Traversal (`..`), null bytes, outside-root symlinks, `.git/` writes, and secret files (`.env*`, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `credentials`, `.npmrc`, `.pypirc`, `.netrc`) are blocked.
- **Container isolation**: Verification commands run on a disposable copy with `--network=none`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, memory/PID limits, non-root `--user`, and optional gVisor (`SANDBOX_RUNTIME=runsc`).
- **API, budget, and log hardening**: Sliding-window API rate limits (`429`), per-run token and USD cost budgets, repository concurrency locks (`409`), `X-Request-ID` trace propagation, and automatic secret scrubbing in structured JSON logs.

---

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, LangGraph, OpenAI SDK (configurable model per agent), SQLAlchemy, PostgreSQL, Alembic
- **Frontend**: Next.js 15 (App Router), TypeScript, Tailwind CSS v4, Vitest, React Testing Library
- **GitHub Integration**: GitHub App JWT + installation token rotation, OAuth login, webhook HMAC verification
- **Sandboxing**: Docker (`--network=none`, `--cap-drop=ALL`, optional gVisor `runsc`)

---

## Repository Layout

```text
repopilot/
  agents/       # Structured Pydantic schemas, prompts, and 5 LLM agent nodes
  approval/     # Tree/plan/report hashing, review package builder, approval gate, CLI
  github/       # GitHub App auth, installation client, branch push, PR creation, webhooks
  graph/        # LangGraph state, analysis/engineering/approval graphs, durable checkpointer
  models/       # SQLAlchemy ORM models (User, Repository, ExecutionRun, Finding, Approval, Audit)
  repo/         # Safe Git wrapper, file reader, path safety, editor, workspace cleanup
  routes/       # FastAPI routes (/health, /auth/*, /runs/*)
  verify/       # Sandbox Docker runner, lint/type/secret gates
  app.py        # FastAPI application factory, rate-limit & trace-ID middleware
  worker.py     # Background worker with stuck-job recovery and cancellation
frontend/       # Next.js web interface (Overview, Architecture, Security, Benchmarks, Runs, Repos)
benchmarks/     # Defect benchmark repositories (off_by_one, null_guard, sql_injection) & scorer
migrations/     # Alembic database migrations
tests/          # Unit, integration, adversarial, and outage test suite
screenshots/    # Interface screenshots
```

---

## Quick Start

### 1. Backend and Database (Local Python)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
```

Initialize the database schema and start the API:

```bash
alembic upgrade head
uvicorn repopilot.app:app --host 127.0.0.1 --port 8000
```

### 2. Docker Compose (PostgreSQL + FastAPI)

```bash
docker compose up --build
```

### 3. Web Interface (Next.js)

```bash
cd frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000 npm run dev
```

Open `http://localhost:3000` in your browser.

### 4. Local CLI Pipeline (Disposable Clone)

```bash
export OPENAI_API_KEY=your_api_key
export REPOPILOT_MODEL=gpt-4.1-mini
python cli.py /path/to/clean-clone "pytest -q" <image-with-your-deps>
```

Without `--push`, no branch or commit leaves your machine.

---

## Configuration

| Variable | Purpose | Default / Notes |
| :--- | :--- | :--- |
| `DATABASE_URL` | SQLAlchemy database URL | `postgresql+psycopg://repopilot:repopilot@localhost:5432/repopilot` |
| `OPENAI_API_KEY` | OpenAI API key for agent calls | Required for live model runs |
| `REPOPILOT_MODEL` | Default model across agents | `gpt-4.1-mini` (per-agent overrides supported) |
| `SANDBOX_RUNTIME` | Optional container runtime | Set `runsc` for gVisor |
| `GITHUB_APP_ID` | GitHub App ID | Required for PR creation |
| `GITHUB_APP_PRIVATE_KEY` | GitHub App PEM private key | Required for PR creation |
| `GITHUB_WEBHOOK_SECRET` | GitHub webhook HMAC secret | Required for `/webhooks` verification |
| `SESSION_SECRET` | Cookie signing secret | Override in production |

---

## Verification and Benchmarks

Run backend linting, static type checking, and tests:

```bash
ruff check repopilot tests
mypy repopilot
pytest
```

Run frontend type checking, unit/component tests, and production build:

```bash
cd frontend
npm run typecheck
npm test
npm run build
```

Run the defect benchmark scoring script against `benchmarks/repos/manifest.json`:

```bash
python -m benchmarks.score --output benchmarks/baseline_results.json
```

---

## Documentation

- [SECURITY.md](SECURITY.md) — Threat boundaries, sandbox isolation, hash-bound approval, and log redaction.
- [API.md](API.md) — HTTP endpoints, session authentication, rate limits, SSE events, and idempotency.

---

## Support

- Maintainer: Vikas Kumar Singh
- Email: [vikaskrsingh2106@gmail.com](mailto:vikaskrsingh2106@gmail.com)
- Issues: [github.com/Mrvikas06/RepoPilot/issues](https://github.com/Mrvikas06/RepoPilot/issues)
