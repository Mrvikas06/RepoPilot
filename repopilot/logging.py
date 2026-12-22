"""Structured JSON logging configuration."""

import contextvars
import json
import logging
import re
import sys
from datetime import UTC, datetime
from typing import Any

_trace_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "repopilot_trace_id", default=None
)


def get_trace_id() -> str | None:
    """Return the active request trace identifier, if any."""
    return _trace_id_var.get()


def set_trace_id(trace_id: str | None) -> contextvars.Token[str | None]:
    """Bind `trace_id` to the current execution context."""
    return _trace_id_var.set(trace_id)


def reset_trace_id(token: contextvars.Token[str | None]) -> None:
    """Restore the previous trace identifier from `token`."""
    _trace_id_var.reset(token)

_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"
        ),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b"), "[REDACTED_OPENAI_KEY]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{16,}\b"), "[REDACTED_GITHUB_PAT]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._\-+/=]{12,}"), r"\1[REDACTED]"),
    (re.compile(r"(x-access-token:)[^@\s]+(@)"), r"\1[REDACTED]\2"),
    (
        re.compile(
            r"(?i)(?<![A-Za-z0-9_-])(api_key|secret|token|password)(\s*[=:]\s*)([^\s,;\"']+)"
        ),
        r"\1\2[REDACTED]",
    ),
)


def redact_secrets(text: str) -> str:
    """Scrub common API keys, tokens, and private keys from log text."""
    redacted = text
    for pattern, replacement in _SECRET_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = redact_secrets(self.formatException(record.exc_info))
        trace_id = get_trace_id()
        if trace_id:
            payload["trace_id"] = trace_id
        return json.dumps(payload, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging with structured JSON output."""
    root = logging.getLogger()
    root.setLevel(level.upper())
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.handlers = [handler]


def get_logger(name: str) -> logging.Logger:
    """Return a named logger."""
    return logging.getLogger(name)
