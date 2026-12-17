"""Tests for the LangGraph RunState model."""

from repopilot.graph.state import RunState


def test_run_state_accepts_partial_pipeline_fields() -> None:
    state: RunState = {
        "run_id": "run-1",
        "repo": "demo",
        "ws": "/tmp/demo",
        "attempts": 0,
        "status": "ANALYZED",
    }
    assert state["run_id"] == "run-1"
    assert state["status"] == "ANALYZED"
