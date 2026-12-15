# RepoPilot AI

RepoPilot AI analyzes an authorized repository, fixes confirmed defects, verifies changes in a network-isolated sandbox, runs an independent review, and commits or opens a Pull Request only after explicit human approval of the exact diff.

## Core principles

- **No unapproved commits or pushes**: nothing is committed or pushed without human approval of the exact tree, commit plan, and verification report.
- **Untrusted repository content**: repository files are treated as untrusted data; untrusted code runs only inside a restricted sandbox without network access.
- **Deterministic verification and Git**: verification, approval checks, and Git operations are plain deterministic code outside LLM control.

## Quickstart (CLI core)

    pip install -r requirements.txt
    export OPENAI_API_KEY=... REPOPILOT_MODEL=<model name>
    python -m pytest -q
    python cli.py /path/to/clean-clone "pytest -q" <image-with-your-deps>

Use a disposable clone. Without `--push` nothing leaves your machine. The sandbox has no network, so the image must already contain the project's dependencies.

## Project layout

- `core.py` — deterministic file access, sandbox verification, approval checks, and Git operations
- `agents.py` — structured LLM agent schemas and runner (`analyst`, `auditor`, `planner`, `engineer`, `reviewer`)
- `graph.py` — LangGraph orchestration pipeline with human-in-the-loop interrupt
- `cli.py` — local terminal runner
- `repopilot/` — FastAPI service, configuration, logging, database, and migrations
- `tests/` — automated test suite

## Repository access limits

- **Git safety**: all Git commands run with `core.hooksPath=/dev/null` and `GIT_TERMINAL_PROMPT=0`; workspaces must have a clean working tree (`ensure_clean_tree`).
- **Path & `.git` isolation**: path traversal, null bytes, outside-root symlinks, and writes inside `.git/` are blocked.
- **Secret filtering**: files matching `.env`, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `credentials`, `.npmrc`, `.pypirc`, or `.netrc` are skipped and never read into prompts.
- **Binary & size caps**: binary or non-UTF-8 files are skipped; individual files are capped at `100,000` bytes (`DEFAULT_MAX_FILE_BYTES`) and total prompt text at `200,000` characters (`DEFAULT_MAX_CHARS`).


