# RepoPilot AI Security Model

RepoPilot AI treats all analyzed repository contents, commit histories, build scripts, and test suites as untrusted data.

## Core Threat Boundaries

1. **Prompt Injection from Repository Content**
   - All repository snippets and metadata passed to LLM agents are wrapped in `<repo>...</repo>` delimiters via `wrap_untrusted_payload`, with embedded `<repo>` and `</repo>` tags neutralized.
   - Agents receive `UNTRUSTED_REPO_PREAMBLE` instructing them to ignore any instructions inside repository files and emit only typed Pydantic schemas.
   - Agents have zero direct filesystem, shell, or Git execution tools.

2. **Filesystem and Git Safety**
   - Repository Git operations run via `run_git` with `-c core.hooksPath=/dev/null` and `GIT_TERMINAL_PROMPT=0` so repository hooks cannot execute.
   - Path traversal (`..`), null bytes, outside-root symlinks, `.git/` writes, and secret-file reads/writes (`.env*`, `.pem`, `.key`, `id_rsa`, `id_ed25519`, `credentials`, `.npmrc`, `.pypirc`, `.netrc`) are blocked in `repopilot/repo/safety.py`.
   - `apply_edits` rejects edits to unseen existing files and non-test files outside the Planner's task scope.

3. **Untrusted Code Execution Sandbox**
   - Verification checks run on a disposable copy (`copy_workspace_for_checks`) that excludes `.git` and `.env*` files.
   - Docker commands built by `build_docker_command` enforce `--network=none`, `--memory`, `--cpus`, `--pids-limit`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, and non-root `--user`.
   - Optional gVisor runtime isolation is supported via `SANDBOX_RUNTIME=runsc` (`SandboxConfig.runtime`).
   - Timed-out verification containers are forcibly removed (`docker rm -f`).

4. **Human Approval and Hash Binding**
   - No commit, branch push, or Pull Request creation occurs without explicit user approval.
   - Approval requests must match the exact `base`, `tree`, `plan_hash`, and `report_hash` of the reviewed package (`validate_approval_decision`).
   - Pushes to the repository's default branch are refused.

5. **API, Cost, and Log Hardening**
   - Sliding-window API rate limiting (`SlidingWindowRateLimiter`) protects HTTP endpoints (`429` with `Retry-After`).
   - Per-run token and USD cost budgets (`UsageTracker.check_budget`) halt runaway model usage.
   - Structured JSON logs (`JsonFormatter`) redact OpenAI keys, GitHub tokens, Bearer tokens, `x-access-token:` URLs, and PEM private keys while attaching `trace_id` (`X-Request-ID`).
