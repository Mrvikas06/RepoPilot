"""OpenAI model client wrapper for structured agent responses."""

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel

from repopilot.config import Settings
from repopilot.errors import (
    ConfigurationError,
    CostLimitError,
    RepoPilotError,
    ValidationError,
)

TModel = TypeVar("TModel", bound=BaseModel)


@dataclass(frozen=True)
class TokenUsage:
    """Token counts for a single model call or aggregated run."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


@dataclass
class UsageTracker:
    """Accumulates per-agent and total token usage across model calls."""

    by_agent: dict[str, TokenUsage] = field(default_factory=dict)
    max_total_tokens: int | None = None
    max_cost_usd: float | None = None
    input_cost_per_1k: float = 0.001
    output_cost_per_1k: float = 0.004

    def record(self, agent_name: str, usage: TokenUsage) -> None:
        prev = self.by_agent.get(agent_name, TokenUsage())
        self.by_agent[agent_name] = TokenUsage(
            input_tokens=prev.input_tokens + usage.input_tokens,
            output_tokens=prev.output_tokens + usage.output_tokens,
            total_tokens=prev.total_tokens + usage.total_tokens,
        )
        self.check_budget()

    @property
    def total(self) -> TokenUsage:
        return TokenUsage(
            input_tokens=sum(u.input_tokens for u in self.by_agent.values()),
            output_tokens=sum(u.output_tokens for u in self.by_agent.values()),
            total_tokens=sum(u.total_tokens for u in self.by_agent.values()),
        )

    @property
    def estimated_cost_usd(self) -> float:
        total = self.total
        return (total.input_tokens / 1000.0) * self.input_cost_per_1k + (
            total.output_tokens / 1000.0
        ) * self.output_cost_per_1k

    def check_budget(self) -> None:
        """Raise CostLimitError if token or USD budget has been exceeded."""
        total_tokens = self.total.total_tokens
        if (
            self.max_total_tokens
            and self.max_total_tokens > 0
            and total_tokens > self.max_total_tokens
        ):
            raise CostLimitError(
                f"Run exceeded token budget ({total_tokens} > {self.max_total_tokens})"
            )
        if (
            self.max_cost_usd
            and self.max_cost_usd > 0
            and self.estimated_cost_usd > self.max_cost_usd
        ):
            raise CostLimitError(
                f"Run exceeded cost budget (${self.estimated_cost_usd:.4f} > "
                f"${self.max_cost_usd:.4f})"
            )


def _extract_usage(response: Any) -> TokenUsage:
    usage = getattr(response, "usage", None)
    if usage is None:
        return TokenUsage()
    inp = int(getattr(usage, "input_tokens", 0) or 0)
    out = int(getattr(usage, "output_tokens", 0) or 0)
    total = int(getattr(usage, "total_tokens", inp + out) or (inp + out))
    return TokenUsage(input_tokens=inp, output_tokens=out, total_tokens=total)


class ModelClient(Protocol):
    """Protocol implemented by live and fake structured-output model clients."""

    def parse(
        self,
        *,
        agent_name: str,
        model: str,
        instructions: str,
        user_input: str,
        schema: type[TModel],
    ) -> TModel:
        """Invoke the model and return a validated Pydantic instance."""
        ...


class ModelCallError(RepoPilotError):
    """Raised when an upstream model call fails or times out."""

    code = "model_call_error"
    status_code = 502


class ModelTimeoutError(ModelCallError):
    """Raised when an upstream model request exceeds its timeout."""

    code = "model_timeout"
    status_code = 504


def _is_timeout_error(exc: Exception) -> bool:
    return isinstance(exc, TimeoutError) or exc.__class__.__name__ == "APITimeoutError"


def _is_retryable_error(exc: Exception) -> bool:
    return _is_timeout_error(exc) or exc.__class__.__name__ in {
        "APIConnectionError",
        "RateLimitError",
        "InternalServerError",
    }


class OpenAIModelClient:
    """Wrapper around the OpenAI Python SDK `responses.parse` API."""

    def __init__(
        self,
        settings: Settings,
        sdk_client: Any | None = None,
        *,
        sleep_fn: Callable[[float], None] = time.sleep,
        retry_backoff_seconds: float = 0.5,
    ) -> None:
        if sdk_client is None and not settings.openai_api_key:
            raise ConfigurationError("OPENAI_API_KEY is required for live model calls")
        self._settings = settings
        self._sleep = sleep_fn
        self._retry_backoff = retry_backoff_seconds
        self.usage = UsageTracker(
            max_total_tokens=settings.run_max_tokens,
            max_cost_usd=settings.run_max_cost_usd,
            input_cost_per_1k=settings.cost_per_1k_input_tokens,
            output_cost_per_1k=settings.cost_per_1k_output_tokens,
        )
        if sdk_client is not None:
            self._client = sdk_client
        else:
            from openai import OpenAI

            self._client = OpenAI(api_key=settings.openai_api_key)

    def parse(
        self,
        *,
        agent_name: str,
        model: str,
        instructions: str,
        user_input: str,
        schema: type[TModel],
    ) -> TModel:
        """Call OpenAI `responses.parse` with bounded retries on transient failures."""
        self.usage.check_budget()
        max_attempts = max(1, self._settings.model_max_retries + 1)
        last_exc: Exception | None = None
        response: Any = None

        for attempt in range(1, max_attempts + 1):
            try:
                response = self._client.responses.parse(
                    model=model,
                    instructions=instructions,
                    text_format=schema,
                    input=user_input,
                    timeout=self._settings.model_timeout_seconds,
                )
                break
            except Exception as exc:
                last_exc = exc
                if attempt < max_attempts and _is_retryable_error(exc):
                    self._sleep(self._retry_backoff * attempt)
                    continue
                if _is_timeout_error(exc):
                    raise ModelTimeoutError(
                        f"{agent_name} model call timed out after "
                        f"{self._settings.model_timeout_seconds}s"
                    ) from exc
                raise ModelCallError(f"{agent_name} model call failed: {exc}") from exc

        if response is None and last_exc is not None:
            raise ModelCallError(f"{agent_name} model call failed: {last_exc}") from last_exc

        parsed = getattr(response, "output_parsed", None)
        if parsed is None:
            raise ValidationError(f"{agent_name} returned no structured output")
        if not isinstance(parsed, schema):
            raise ValidationError(f"{agent_name} returned unexpected schema type")
        self.usage.record(agent_name, _extract_usage(response))
        return parsed


@dataclass(frozen=True)
class RecordedCall:
    """Captured invocation metadata from FakeModelClient."""

    agent_name: str
    model: str
    instructions: str
    user_input: str


class FakeModelClient:
    """Deterministic in-memory ModelClient for offline tests and fixtures."""

    def __init__(
        self,
        responses: dict[str, BaseModel | Callable[[str], BaseModel]],
        *,
        max_total_tokens: int | None = None,
        max_cost_usd: float | None = None,
    ) -> None:
        self._responses = responses
        self.calls: list[RecordedCall] = []
        self.usage = UsageTracker(
            max_total_tokens=max_total_tokens,
            max_cost_usd=max_cost_usd,
        )

    def parse(
        self,
        *,
        agent_name: str,
        model: str,
        instructions: str,
        user_input: str,
        schema: type[TModel],
    ) -> TModel:
        """Return the configured response for `agent_name` and validate its schema."""
        self.usage.check_budget()
        self.calls.append(
            RecordedCall(
                agent_name=agent_name,
                model=model,
                instructions=instructions,
                user_input=user_input,
            )
        )
        if agent_name not in self._responses:
            raise ValidationError(f"No fake response configured for {agent_name}")
        entry = self._responses[agent_name]
        result = entry(user_input) if callable(entry) else entry
        if not isinstance(result, schema):
            raise ValidationError(
                f"Fake response for {agent_name} does not match {schema.__name__}"
            )
        self.usage.record(agent_name, TokenUsage(input_tokens=10, output_tokens=5, total_tokens=15))
        return result
