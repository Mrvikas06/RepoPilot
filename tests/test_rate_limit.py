"""Tests for API sliding-window rate limiting."""

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.config import Settings
from repopilot.rate_limit import SlidingWindowRateLimiter


def test_rate_limiter_window_expiry() -> None:
    now = [100.0]
    limiter = SlidingWindowRateLimiter(
        max_requests=2,
        window_seconds=10,
        clock=lambda: now[0],
    )
    allowed1, rem1, _ = limiter.check("ip:1.2.3.4")
    allowed2, rem2, _ = limiter.check("ip:1.2.3.4")
    allowed3, rem3, retry = limiter.check("ip:1.2.3.4")

    assert (allowed1, rem1) == (True, 1)
    assert (allowed2, rem2) == (True, 0)
    assert (allowed3, rem3) == (False, 0)
    assert retry >= 1

    now[0] = 111.0
    allowed4, rem4, _ = limiter.check("ip:1.2.3.4")
    assert (allowed4, rem4) == (True, 1)


def test_api_rate_limit_middleware_returns_429_and_exempts_health() -> None:
    app = create_app(
        Settings(
            database_url="sqlite:///:memory:",
            api_rate_limit_requests=2,
            api_rate_limit_window_seconds=60,
        )
    )
    with TestClient(app) as client:
        assert client.get("/auth/me").status_code == 401
        assert client.get("/auth/me").status_code == 401
        blocked = client.get("/auth/me")
        assert blocked.status_code == 429
        assert blocked.json()["error"] == "rate_limit_exceeded"
        assert "Retry-After" in blocked.headers

        # Health endpoint remains reachable even when client is rate-limited
        assert client.get("/health").status_code == 200
