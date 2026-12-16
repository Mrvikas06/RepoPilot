"""Tests for OpenAI model client wrapper."""

from types import SimpleNamespace

import pytest

from repopilot.agents.client import (
    FakeModelClient,
    ModelCallError,
    ModelTimeoutError,
    OpenAIModelClient,
)
from repopilot.agents.schemas import Analysis
from repopilot.config import Settings
from repopilot.errors import ConfigurationError, ValidationError


class _StubResponses:
    def __init__(
        self,
        result: object | None = None,
        exc: Exception | None = None,
        outcomes: list[object] | None = None,
    ) -> None:
        self._result = result
        self._exc = exc
        self._outcomes = list(outcomes) if outcomes is not None else None
        self.calls: list[dict[str, object]] = []

    def parse(self, **kwargs: object) -> object:
        self.calls.append(kwargs)
        if self._outcomes is not None:
            outcome = self._outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        if self._exc is not None:
            raise self._exc
        return self._result


class _StubOpenAI:
    def __init__(self, responses: _StubResponses) -> None:
        self.responses = responses


def test_openai_client_requires_api_key_when_no_sdk_injected() -> None:
    settings = Settings(_env_file=None, openai_api_key=None)
    with pytest.raises(ConfigurationError):
        OpenAIModelClient(settings)


def test_openai_client_parses_structured_output() -> None:
    expected = Analysis(summary="ok", languages=["Python"])
    stub_responses = _StubResponses(result=SimpleNamespace(output_parsed=expected))
    settings = Settings(_env_file=None, openai_api_key="test-key")
    client = OpenAIModelClient(settings, sdk_client=_StubOpenAI(stub_responses))

    parsed = client.parse(
        agent_name="analyst",
        model="gpt-4.1-mini",
        instructions="analyze",
        user_input="<repo>{}</repo>",
        schema=Analysis,
    )
    assert parsed == expected
    assert stub_responses.calls[0]["model"] == "gpt-4.1-mini"
    assert stub_responses.calls[0]["timeout"] == 60.0


def test_openai_client_raises_on_missing_output_or_sdk_error() -> None:
    settings = Settings(_env_file=None, openai_api_key="test-key")
    empty_client = OpenAIModelClient(
        settings,
        sdk_client=_StubOpenAI(_StubResponses(result=SimpleNamespace(output_parsed=None))),
    )
    with pytest.raises(ValidationError):
        empty_client.parse(
            agent_name="analyst",
            model="gpt-4.1-mini",
            instructions="analyze",
            user_input="<repo>{}</repo>",
            schema=Analysis,
        )

    failing_client = OpenAIModelClient(
        settings,
        sdk_client=_StubOpenAI(_StubResponses(exc=RuntimeError("boom"))),
    )
    with pytest.raises(ModelCallError):
        failing_client.parse(
            agent_name="analyst",
            model="gpt-4.1-mini",
            instructions="analyze",
            user_input="<repo>{}</repo>",
            schema=Analysis,
        )


def test_openai_client_maps_timeout_to_model_timeout_error() -> None:
    settings = Settings(
        _env_file=None,
        openai_api_key="test-key",
        model_timeout_seconds=12.5,
        model_max_retries=0,
    )
    timeout_client = OpenAIModelClient(
        settings,
        sdk_client=_StubOpenAI(_StubResponses(exc=TimeoutError("timed out"))),
    )
    with pytest.raises(ModelTimeoutError) as exc_info:
        timeout_client.parse(
            agent_name="analyst",
            model="gpt-4.1-mini",
            instructions="analyze",
            user_input="<repo>{}</repo>",
            schema=Analysis,
        )
    assert exc_info.value.status_code == 504
    assert "12.5s" in exc_info.value.message


def test_openai_client_retries_transient_errors_and_succeeds() -> None:
    expected = Analysis(summary="recovered", languages=["Python"])
    sleeps: list[float] = []
    stub_responses = _StubResponses(
        outcomes=[
            TimeoutError("first timeout"),
            SimpleNamespace(output_parsed=expected),
        ]
    )
    settings = Settings(_env_file=None, openai_api_key="test-key", model_max_retries=2)
    client = OpenAIModelClient(
        settings,
        sdk_client=_StubOpenAI(stub_responses),
        sleep_fn=sleeps.append,
        retry_backoff_seconds=0.25,
    )
    parsed = client.parse(
        agent_name="analyst",
        model="gpt-4.1-mini",
        instructions="analyze",
        user_input="<repo>{}</repo>",
        schema=Analysis,
    )
    assert parsed == expected
    assert len(stub_responses.calls) == 2
    assert sleeps == [0.25]


def test_openai_client_tracks_token_usage_per_agent_and_total() -> None:
    expected = Analysis(summary="ok", languages=["Python"])
    usage = SimpleNamespace(input_tokens=120, output_tokens=45, total_tokens=165)
    stub = _StubResponses(result=SimpleNamespace(output_parsed=expected, usage=usage))
    settings = Settings(_env_file=None, openai_api_key="test-key")
    client = OpenAIModelClient(settings, sdk_client=_StubOpenAI(stub))

    client.parse(
        agent_name="analyst",
        model="gpt-4.1-mini",
        instructions="analyze",
        user_input="<repo>{}</repo>",
        schema=Analysis,
    )
    client.parse(
        agent_name="analyst",
        model="gpt-4.1-mini",
        instructions="analyze",
        user_input="<repo>{}</repo>",
        schema=Analysis,
    )

    assert client.usage.by_agent["analyst"].input_tokens == 240
    assert client.usage.by_agent["analyst"].output_tokens == 90
    assert client.usage.total.total_tokens == 330


def test_fake_model_client_records_calls_and_validates_schema() -> None:
    expected = Analysis(summary="fake", languages=["Python"])
    fake = FakeModelClient({"analyst": expected})

    result = fake.parse(
        agent_name="analyst",
        model="fake-model",
        instructions="analyze",
        user_input="<repo>{}</repo>",
        schema=Analysis,
    )
    assert result == expected
    assert len(fake.calls) == 1
    assert fake.usage.total.total_tokens == 15

    with pytest.raises(ValidationError):
        fake.parse(
            agent_name="auditor",
            model="fake-model",
            instructions="audit",
            user_input="<repo>{}</repo>",
            schema=Analysis,
        )
