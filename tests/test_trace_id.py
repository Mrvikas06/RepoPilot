"""Tests for request trace identifier propagation and logging."""

import io
import json
import logging

from fastapi.testclient import TestClient

from repopilot.app import create_app
from repopilot.config import Settings
from repopilot.logging import JsonFormatter, set_trace_id


def test_request_sets_and_echoes_trace_id_header() -> None:
    app = create_app(Settings(database_url="sqlite:///:memory:"))
    with TestClient(app) as client:
        res1 = client.get("/health")
        assert res1.status_code == 200
        assert len(res1.headers["X-Request-ID"]) >= 16

        res2 = client.get("/health", headers={"X-Request-ID": "trace-custom-123"})
        assert res2.status_code == 200
        assert res2.headers["X-Request-ID"] == "trace-custom-123"


def test_json_formatter_includes_active_trace_id() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("repopilot.trace")
    logger.handlers = [handler]
    logger.setLevel(logging.INFO)
    logger.propagate = False

    token = set_trace_id("trace-xyz-999")
    try:
        logger.info("processing request")
    finally:
        from repopilot.logging import _trace_id_var

        _trace_id_var.reset(token)

    data = json.loads(stream.getvalue().strip())
    assert data["trace_id"] == "trace-xyz-999"
