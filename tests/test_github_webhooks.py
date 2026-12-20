"""Tests for GitHub webhook signature verification."""

import hashlib
import hmac

import pytest

from repopilot.github.webhooks import WebhookSignatureError, verify_webhook_signature


def _sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def test_verify_webhook_signature_accepts_valid_hmac_and_rejects_bad_sig() -> None:
    body = b'{"action":"opened"}'
    secret = "whsec_test_secret"
    verify_webhook_signature(body, _sign(body, secret), secret)

    with pytest.raises(WebhookSignatureError):
        verify_webhook_signature(body, "sha256=deadbeef", secret)
