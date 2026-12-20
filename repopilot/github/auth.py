"""GitHub App JWT signing and installation access token management."""

import time

import jwt

from repopilot.errors import ConfigurationError


def sign_app_jwt(
    app_id: str,
    private_key_pem: str,
    *,
    now: float | None = None,
    ttl_seconds: int = 540,
) -> str:
    """Create a short-lived RS256 JWT for GitHub App authentication."""
    if not app_id.strip() or not private_key_pem.strip():
        raise ConfigurationError("GitHub App ID and private key are required to sign JWT")
    issued_at = int(time.time() if now is None else now)
    payload = {
        "iat": issued_at - 60,
        "exp": issued_at + min(ttl_seconds, 600),
        "iss": app_id.strip(),
    }
    token = jwt.encode(payload, private_key_pem, algorithm="RS256")
    return str(token)
