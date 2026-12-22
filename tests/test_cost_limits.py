"""Tests for per-run token and cost budget enforcement."""

import pytest
from pydantic import BaseModel

from repopilot.agents.client import FakeModelClient, TokenUsage, UsageTracker
from repopilot.errors import CostLimitError


class _DummyOut(BaseModel):
    ok: bool = True


def test_usage_tracker_enforces_token_and_cost_limits() -> None:
    tracker = UsageTracker(max_total_tokens=100, max_cost_usd=1.0)
    tracker.record("analyst", TokenUsage(input_tokens=60, output_tokens=40, total_tokens=100))
    assert tracker.total.total_tokens == 100

    with pytest.raises(CostLimitError, match="token budget"):
        tracker.record("auditor", TokenUsage(input_tokens=1, output_tokens=0, total_tokens=1))

    cost_tracker = UsageTracker(
        max_total_tokens=100_000,
        max_cost_usd=0.01,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.02,
    )
    with pytest.raises(CostLimitError, match="cost budget"):
        cost_tracker.record(
            "engineer", TokenUsage(input_tokens=1000, output_tokens=500, total_tokens=1500)
        )


def test_fake_model_client_stops_when_token_budget_exceeded() -> None:
    client = FakeModelClient(
        {"analyst": _DummyOut()},
        max_total_tokens=20,
    )
    client.parse(
        agent_name="analyst",
        model="gpt-4.1-mini",
        instructions="test",
        user_input="hi",
        schema=_DummyOut,
    )
    with pytest.raises(CostLimitError):
        client.parse(
            agent_name="analyst",
            model="gpt-4.1-mini",
            instructions="test",
            user_input="hi again",
            schema=_DummyOut,
        )
