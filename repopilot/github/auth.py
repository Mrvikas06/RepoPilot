"""GitHub App JWT signing and installation access token management."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

import httpx
import jwt

from repopilot.config import Settings
from repopilot.errors import ConfigurationError, RepoPilotError


class GitHubAuthError(RepoPilotError):
    """Raised when GitHub App authentication or token exchange fails."""

    code = "github_auth_error"
    status_code = 502


@dataclass(frozen=True)
class InstallationToken:
    """Short-lived GitHub App installation access token."""

    token: str
    expires_at: float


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


class GitHubTokenManager:
    """Fetches and caches GitHub App installation access tokens."""

    def __init__(
        self,
        settings: Settings,
        *,
        http_client: httpx.Client | None = None,
        now_fn: Callable[[], float] = time.time,
    ) -> None:
        self._settings = settings
        self._now = now_fn
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            base_url=settings.github_api_base_url,
            timeout=15.0,
        )
        self._cache: dict[int, InstallationToken] = {}

    def close(self) -> None:
        """Close the underlying HTTP client if owned by this manager."""
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> "GitHubTokenManager":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def fetch_installation_token(self, installation_id: int) -> InstallationToken:
        """Exchange an App JWT for a fresh installation access token."""
        app_id, pem = self._settings.require_github_app_credentials()
        app_jwt = sign_app_jwt(app_id, pem, now=self._now())
        resp = self._client.post(
            f"/app/installations/{installation_id}/access_tokens",
            headers={
                "Authorization": f"Bearer {app_jwt}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        if resp.status_code >= 400:
            raise GitHubAuthError(
                f"Failed to fetch installation token ({resp.status_code}): {resp.text}"
            )
        data = resp.json()
        expires_iso = str(data["expires_at"]).replace("Z", "+00:00")
        expires_at = datetime.fromisoformat(expires_iso).timestamp()
        token_obj = InstallationToken(token=str(data["token"]), expires_at=expires_at)
        self._cache[installation_id] = token_obj
        return token_obj

    def get_token(self, installation_id: int, *, refresh_buffer_seconds: float = 60.0) -> str:
        """Return a valid cached installation token, refreshing if near or past expiry."""
        cached = self._cache.get(installation_id)
        if cached is not None and (self._now() + refresh_buffer_seconds) < cached.expires_at:
            return cached.token
        return self.fetch_installation_token(installation_id).token
