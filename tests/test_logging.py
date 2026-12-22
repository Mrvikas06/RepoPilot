"""Tests for structured JSON logging."""

import io
import json
import logging

from repopilot.logging import JsonFormatter, configure_logging, get_logger


def test_json_formatter_outputs_valid_json():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("repopilot.test")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info("hello %s", "world")

    data = json.loads(stream.getvalue().strip())
    assert data["level"] == "INFO"
    assert data["logger"] == "repopilot.test"
    assert data["message"] == "hello world"
    assert "timestamp" in data


def test_configure_logging_sets_level():
    configure_logging("WARNING")
    logger = get_logger("repopilot.configured")
    assert logging.getLogger().level == logging.WARNING
    assert logger.name == "repopilot.configured"


def test_json_formatter_redacts_secrets():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("repopilot.secrets")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info(
        "using sk-proj-abcdef1234567890ghij and ghs_1234567890abcdef1234 "
        "url=https://x-access-token:ghs_secret999@github.com/org/repo.git "
        "Authorization: Bearer tok_super_secret_value_123"
    )

    raw = stream.getvalue().strip()
    assert "sk-proj-abcdef1234567890ghij" not in raw
    assert "ghs_1234567890abcdef1234" not in raw
    assert "ghs_secret999" not in raw
    assert "tok_super_secret_value_123" not in raw
    data = json.loads(raw)
    assert "[REDACTED_OPENAI_KEY]" in data["message"]
    assert "[REDACTED_GITHUB_TOKEN]" in data["message"]
    assert "x-access-token:[REDACTED]@" in data["message"]
