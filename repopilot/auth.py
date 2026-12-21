"""Signed session tokens and authentication dependencies."""

import base64
import hashlib
import hmac
import json
import time

from repopilot.errors import UnauthorizedError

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
