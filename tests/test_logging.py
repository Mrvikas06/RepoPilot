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
