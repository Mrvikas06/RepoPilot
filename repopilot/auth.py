"""Signed session tokens and authentication dependencies."""

import base64
import hashlib
import hmac
import json
import time
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from repopilot.db import get_db_session
from repopilot.errors import ForbiddenError, NotFoundError, UnauthorizedError
from repopilot.models.entities import ExecutionRun, Repository, User

SESSION_COOKIE_NAME = "repopilot_session"


def create_session_token(
    user_id: int,
    secret: str,
    *,
    ttl_seconds: int = 86_400,
    now: float | None = None,
) -> str:
    """Create an HMAC-SHA256 signed session token for `user_id`."""
    issued = int(time.time() if now is None else now)
    payload = {"uid": user_id, "exp": issued + ttl_seconds}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    body = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def verify_session_token(
    token: str,
    secret: str,
    *,
    now: float | None = None,
) -> int:
    """Verify `token` signature and expiry, returning the authenticated `user_id`."""
    if "." not in token:
        raise UnauthorizedError("Invalid session token")
    body, sig = token.split(".", 1)
    expected = hmac.new(secret.encode("utf-8"), body.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        raise UnauthorizedError("Invalid session signature")
    padded = body + "=" * (-len(body) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise UnauthorizedError("Malformed session payload") from exc
    current = time.time() if now is None else now
    if current > float(payload.get("exp", 0)):
        raise UnauthorizedError("Session expired")
    return int(payload["uid"])


def get_current_user(
    request: Request,
    session: Annotated[Session, Depends(get_db_session)],
) -> User:
    """Resolve and return the authenticated User from cookie or Bearer header."""
    token = request.cookies.get(SESSION_COOKIE_NAME)
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.removeprefix("Bearer ").strip()
    if not token:
        raise UnauthorizedError("Authentication required")

    user_id = verify_session_token(token, request.app.state.settings.session_secret)
    user = session.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Authenticated user no longer exists")
    return user


def get_owned_repository(session: Session, repository_id: int, user: User) -> Repository:
    """Load `Repository` and enforce that `user` is its owner."""
    repo = session.get(Repository, repository_id)
    if repo is None:
        raise NotFoundError(f"Repository {repository_id} not found")
    if repo.owner_id != user.id:
        raise ForbiddenError("You do not own this repository")
    return repo


def get_owned_run(session: Session, run_id: str, user: User) -> ExecutionRun:
    """Load `ExecutionRun` and enforce that `user` is its owner."""
    run = session.get(ExecutionRun, run_id)
    if run is None:
        raise NotFoundError(f"Run {run_id} not found")
    if run.user_id != user.id:
        raise ForbiddenError("You do not own this execution run")
    return run
