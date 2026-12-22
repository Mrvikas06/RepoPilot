# RepoPilot AI HTTP API Guide

All authenticated endpoints require the `repopilot_session` HTTP-only cookie issued during GitHub OAuth login. Every response includes an `X-Request-ID` trace header, and non-health endpoints return `X-RateLimit-Remaining` (or `429` with `Retry-After` when rate-limited).

## Health

- `GET /health` — Service liveness (`{"status": "ok", "environment": ..., "version": ...}`). Exempt from rate limiting.
- `GET /health/db` — Database readiness check. Returns `503` (`database_error`) during a database outage.

## Authentication and Repositories

- `GET /auth/github/login` — Returns `{"authorize_url": ..., "state": ...}` for GitHub OAuth.
- `GET /auth/github/callback?code=...&state=...` — Exchanges OAuth code, upserts the user, sets `repopilot_session`.
- `GET /auth/me` — Returns the authenticated user profile.
- `POST /auth/logout` — Clears `repopilot_session`.
- `GET /auth/repositories` — Lists repositories owned by the authenticated user.

## Execution Runs

- `POST /runs` — Queue a new run:
  ```json
  {
    "repository_id": 1,
    "checks": {"tests": "pytest -q"},
    "workspace": "/path/to/clean-clone",
    "image": "repopilot-sandbox:latest"
  }
  ```
  Returns `201 Created`. Returns `409 Conflict` if the repository already has an active run (`QUEUED`, `RUNNING`, or `AWAITING_APPROVAL`).
- `GET /runs` — List runs owned by the authenticated user.
- `GET /runs/{run_id}` — Get run details and findings.
- `GET /runs/{run_id}/events` — Stream live run audit events via Server-Sent Events (`text/event-stream`).
- `GET /runs/{run_id}/review` — Fetch the review package (`base`, `tree`, `commits`, `plan_hash`, `report`, `report_hash`, `diff`).

## Approval, Changes, Rejection, and Cancellation

- `POST /runs/{run_id}/approve` — Approve the exact reviewed package (`base`, `tree`, `plan_hash`, `report_hash`, `request_id` or `Idempotency-Key` header). Idempotent per `request_id`.
- `POST /runs/{run_id}/request-changes` — Submit non-empty `feedback` (and `request_id`) to re-enter repair.
- `POST /runs/{run_id}/reject` — Reject the proposed changes (`reason`, `request_id`).
- `POST /runs/{run_id}/cancel` — Safely cancel a `QUEUED`, `RUNNING`, or `AWAITING_APPROVAL` run. Returns `409` for terminal runs (`COMPLETED`, `FAILED`, `REJECTED`).
