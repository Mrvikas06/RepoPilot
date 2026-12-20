"""Tests for GitHub webhook signature verification."""

import hashlib
import hmac

import pytest

from repopilot.errors import ConfigurationError
from repopilot.github.webhooks import WebhookSignatureError, verify_webhook_signature


def _sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_verify_webhook_signature_accepts_valid_hmac_and_rejects_bad_sig() -> None:
    body = b'{"action":"opened"}'
    secret = "whsec_test_secret"
    verify_webhook_signature(body, _sign(body, secret), secret)

    with pytest.raises(WebhookSignatureError):
        verify_webhook_signature(body, "sha256=deadbeef", secret)


@pytest.mark.parametrize("bad_header", [None, "", "sha1=abc123", "deadbeef"])
def test_verify_webhook_signature_rejects_missing_or_wrong_prefix(bad_header: str | None) -> None:
    with pytest.raises(WebhookSignatureError):
        verify_webhook_signature(b"{}", bad_header, "whsec_test_secret")


def test_verify_webhook_signature_rejects_tampered_body_wrong_secret_and_empty_secret() -> None:
    body = b'{"action":"synchronize"}'
    secret = "whsec_test_secret"
    sig = _sign(body, secret)

    with pytest.raises(WebhookSignatureError):
        verify_webhook_signature(b'{"action":"closed"}', sig, secret)
    with pytest.raises(WebhookSignatureError):
        verify_webhook_signature(body, sig, "wrong_secret")
    with pytest.raises(ConfigurationError):
        verify_webhook_signature(body, sig, "")
