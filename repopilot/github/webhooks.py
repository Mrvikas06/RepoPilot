"""GitHub webhook HMAC-SHA256 signature verification."""

import hashlib
import hmac

from repopilot.errors import ConfigurationError, RepoPilotError


class WebhookSignatureError(RepoPilotError):
    """Raised when a GitHub webhook signature is missing or invalid."""

    code = "invalid_webhook_signature"
    status_code = 401


def verify_webhook_signature(
    payload_body: bytes,
    signature_header: str | None,
    secret: str,
) -> None:
    """Verify `X-Hub-Signature-256` against `payload_body` using constant-time compare."""
    if not secret:
        raise ConfigurationError("GITHUB_WEBHOOK_SECRET is required to verify webhooks")
    if not signature_header or not signature_header.startswith("sha256="):
        raise WebhookSignatureError("Missing or malformed X-Hub-Signature-256 header")

    digest = hmac.new(secret.encode("utf-8"), payload_body, hashlib.sha256).hexdigest()
    expected = f"sha256={digest}"
    if not hmac.compare_digest(expected, signature_header.strip()):
        raise WebhookSignatureError("Webhook signature verification failed")
