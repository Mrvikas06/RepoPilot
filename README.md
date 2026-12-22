# RepoPilot AI

RepoPilot AI is an automated engineering assistant that analyzes an authorized repository, identifies confirmed defects, implements targeted fixes, verifies changes in a network-isolated sandbox, runs an independent review, and commits or opens a Pull Request only after explicit human approval of the exact diff.

## Overview

RepoPilot AI separates LLM reasoning from deterministic execution:

- **Structured LLM agents** (`analyst`, `auditor`, `planner`, `engineer`, `reviewer`) operate strictly on text payloads and return typed Pydantic schemas. They have no direct access to disk, shell, or Git.
- **Deterministic services** handle repository reading, path validation, sandboxed test execution, approval hash verification, and Git branching/committing.
- **Human-in-the-loop approval** pauses the LangGraph workflow before any commit or push, requiring explicit approval of the exact Git tree hash, commit plan hash, and verification report hash.

## Security and Safety Guarantees

- **No unapproved commits or pushes**: Nothing is committed or pushed without human approval matching the exact reviewed tree, plan, and report digests.
- **Untrusted repository isolation**: Repository contents are wrapped as untrusted data and never executed outside a restricted sandbox without network access.
- **Git hook protection**: Repository Git commands execute with `core.hooksPath=/dev/null` and `GIT_TERMINAL_PROMPT=0`, and require a clean working tree (`ensure_clean_tree`).
- **Path and `.git` isolation**: Path traversal, null bytes, outside-root symlinks, and writes inside `.git/` are blocked.
- **Secret filtering**: Files matching `.env`, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `credentials`, `.npmrc`, `.pypirc`, or `.netrc` are skipped and never exposed to prompts.
- **Binary and size caps**: Binary or non-UTF-8 files are skipped; individual files are capped at `100,000` bytes (`DEFAULT_MAX_FILE_BYTES`) and total prompt text at `200,000` characters (`DEFAULT_MAX_CHARS`).

## Project Structure

- `core.py` — Deterministic file access, sandbox verification, approval validation, and Git operations.
- `agents.py` — Pydantic output schemas and OpenAI structured-output runner for the five agents.
- `graph.py` — LangGraph state machine (`analyze` -> `plan` -> `implement` -> `check` -> `package` -> `approval` -> `deliver`).
- `cli.py` — Local terminal runner for disposable clones.
- `repopilot/` — FastAPI application, configuration (`config.py`), JSON logging with secret redaction and trace IDs (`logging.py`), rate limiting (`rate_limit.py`), domain errors (`errors.py`), SQLAlchemy database helpers (`db.py`), HTTP routes (`routes/`), background worker (`worker.py`), GitHub App integration (`github/`), and safe repository access (`repo/`).
- `frontend/` — Next.js App Router web interface (TypeScript, Tailwind CSS) for GitHub login, run dashboard, repository picker, live SSE progress, split diff viewer, gate/reviewer panels, and hash-bound approval.
- `benchmarks/` — Defect benchmark repositories (`benchmarks/repos/`), scoring runner (`benchmarks/score.py`), and baseline results (`benchmarks/baseline_results.json`).
- `migrations/` — Alembic migration environment.
- `tests/` — Automated unit, integration, and adversarial test suite.

## Getting Started

### Prerequisites

- Python 3.11+
- Git
- Docker and Docker Compose (for containerized API, PostgreSQL, and sandboxed verification)

### Local Setup

Create a virtual environment and install pinned dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp .env.example .env
```

### Running the CLI Pipeline

Run against a clean, disposable clone using a Docker image that already contains the target project's dependencies (the verification sandbox runs with `--network=none`):

```bash
export OPENAI_API_KEY=your_api_key
export REPOPILOT_MODEL=gpt-4.1-mini
python cli.py /path/to/clean-clone "pytest -q" <image-with-your-deps>
```

Without `--push`, nothing leaves your machine.

### Running the API and PostgreSQL

Start PostgreSQL and the FastAPI service with Docker Compose:

```bash
docker compose up --build
```

Available endpoints:

- `GET /health` — Service liveness check.
- `GET /health/db` — PostgreSQL connectivity check.

### GitHub App Configuration

To open Pull Requests on authorized repositories, configure a GitHub App with:

- **Repository permissions**: `Contents: Read & write`, `Pull requests: Read & write`, `Checks: Read-only`, `Metadata: Read-only`.
- **Webhook events**: `pull_request`, `check_suite`, `installation`.
- **Environment variables**: `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY` (PEM), `GITHUB_WEBHOOK_SECRET`, and `GITHUB_API_BASE_URL` (defaults to `https://api.github.com`).

### Web Interface

Start the Next.js frontend in development mode:

```bash
cd frontend
npm install
npm run dev
```

Frontend checks:

```bash
cd frontend
npm run typecheck
npm test
npm run build
```

### Interface Screenshots

#### Startup Loading Screen
![Startup Loading Screen](screenshots/splash.png)

#### Overview & Hero
![Overview](screenshots/overview.png)

#### Architecture & 8-Stage Flow Diagram
![Architecture](screenshots/architecture.png)

#### Security Model & Isolation Flags
![Security](screenshots/security.png)

#### Defect Benchmarks
![Benchmarks](screenshots/benchmarks.png)

#### Execution Runs
![Runs](screenshots/runs.png)

#### Authorized Repositories
![Repositories](screenshots/repos.png)

#### GitHub Sign In
![Login](screenshots/login.png)

### Defect Benchmarks

Run the baseline benchmark scoring script:

```bash
python -m benchmarks.score --output benchmarks/baseline_results.json
```

### Documentation

- [SECURITY.md](SECURITY.md) — Threat boundaries, sandbox isolation, hash-bound approval, and secret redaction.
- [API.md](API.md) — HTTP endpoints, session authentication, rate limits, and idempotency.

### Linting, Type Checking, and Tests

```bash
ruff check repopilot tests
mypy repopilot
pytest
```
