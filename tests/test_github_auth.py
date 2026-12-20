"""Tests for GitHub App JWT signing and installation token refresh."""

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from repopilot.config import Settings
from repopilot.github.auth import GitHubAuthError, GitHubTokenManager, sign_app_jwt


def _generate_rsa_pem() -> tuple[str, str]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub = key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv, pub


def test_sign_app_jwt_produces_valid_rs256_claims() -> None:
    priv_pem, pub_pem = _generate_rsa_pem()
    token = sign_app_jwt("98765", priv_pem, now=1_700_000_000, ttl_seconds=540)
    decoded = jwt.decode(token, pub_pem, algorithms=["RS256"], options={"verify_exp": False})
    assert decoded["iss"] == "98765"
    assert decoded["iat"] == 1_699_999_940
    assert decoded["exp"] == 1_700_000_540


def test_fetch_installation_token_exchanges_jwt_for_token() -> None:
    priv_pem, _ = _generate_rsa_pem()

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/app/installations/42/access_tokens"
        assert request.headers["Authorization"].startswith("Bearer ")
        return httpx.Response(
            201,
            json={"token": "ghs_test_token", "expires_at": "2030-01-01T00:00:00Z"},
        )

    client = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))
    settings = Settings(_env_file=None, github_app_id="98765", github_app_private_key=priv_pem)
    manager = GitHubTokenManager(settings, http_client=client, now_fn=lambda: 1_700_000_000.0)
    tok = manager.fetch_installation_token(42)
    assert tok.token == "ghs_test_token"
    assert tok.expires_at > 1_700_000_000.0


def test_get_token_caches_valid_and_refreshes_expired() -> None:
    priv_pem, _ = _generate_rsa_pem()
    current_time = 1_700_000_000.0
    call_count = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            201,
            json={"token": f"ghs_tok_{call_count}", "expires_at": "2023-11-14T22:20:00Z"},
        )

    client = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))
    settings = Settings(_env_file=None, github_app_id="98765", github_app_private_key=priv_pem)
    manager = GitHubTokenManager(settings, http_client=client, now_fn=lambda: current_time)

    # First call fetches token (expires at 1_700_000_400)
    assert manager.get_token(42) == "ghs_tok_1"
    # Still valid 100s later -> cached
    current_time = 1_700_000_100.0
    assert manager.get_token(42) == "ghs_tok_1"
    assert call_count == 1
    # Within 60s refresh buffer -> refreshes
    current_time = 1_700_000_350.0
    assert manager.get_token(42) == "ghs_tok_2"
    assert call_count == 2


def test_token_manager_isolates_installations_and_raises_on_auth_error() -> None:
    priv_pem, _ = _generate_rsa_pem()

    def handler(request: httpx.Request) -> httpx.Response:
        if "/installations/99/" in request.url.path:
            return httpx.Response(401, json={"message": "Bad credentials"})
        inst_id = request.url.path.split("/")[3]
        return httpx.Response(
            201,
            json={"token": f"ghs_inst_{inst_id}", "expires_at": "2030-01-01T00:00:00Z"},
        )

    client = httpx.Client(base_url="https://api.github.com", transport=httpx.MockTransport(handler))
    settings = Settings(_env_file=None, github_app_id="98765", github_app_private_key=priv_pem)
    manager = GitHubTokenManager(settings, http_client=client, now_fn=lambda: 1_700_000_000.0)

    assert manager.get_token(10) == "ghs_inst_10"
    assert manager.get_token(20) == "ghs_inst_20"
    with pytest.raises(GitHubAuthError):
        manager.get_token(99)


def test_token_manager_context_manager_closes_owned_client() -> None:
    settings = Settings(_env_file=None, github_app_id="1", github_app_private_key="k")
    with GitHubTokenManager(settings) as manager:
        assert manager._client.is_closed is False
    assert manager._client.is_closed is True
