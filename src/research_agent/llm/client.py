"""Single entry point for every model call: one place to log tokens, latency and cost."""

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import openai
from openai import OpenAI
from pydantic import BaseModel, ValidationError

from research_agent.config import PRICES_PER_1M, ModelConfig, role_config, spec_config

logger = logging.getLogger("research_agent.llm")

MAX_RETRIES = 2
# the sdk's own retries sleep inside the call; ours sleep outside the semaphore
RETRYABLE = (openai.APIConnectionError, openai.RateLimitError, openai.InternalServerError)

# client-wide, shared by every role and branch (ollama serves one request at a time by default)
_max_concurrency = int(os.getenv("LLM_MAX_CONCURRENCY", "1"))
if _max_concurrency < 1:
    raise ValueError(f"LLM_MAX_CONCURRENCY={_max_concurrency}; expected >= 1")
_SEM = threading.Semaphore(_max_concurrency)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ChatResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    # None = no known price, shown as "n/a"
    est_cost_usd: float | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    parsed: BaseModel | None = None


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float | None:
    price = PRICES_PER_1M.get(model)
    if price is None:
        return None
    price_in, price_out = price
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


def _parse_tool_calls(raw_calls: Any, model: str) -> list[ToolCall]:
    """A call whose arguments aren't a json object is dropped, so it reads as a reply with no
    tool call (a 9B model does emit broken json) instead of raising out of the port."""
    calls = []
    for tc in raw_calls or []:
        # the sdk hands arguments over as a raw json string
        try:
            args = json.loads(tc.function.arguments)
        except (ValueError, TypeError):
            args = None
        if not isinstance(args, dict):
            logger.warning(
                json.dumps(
                    {"event": "llm_tool_call_malformed", "model": model, "tool": tc.function.name}
                )
            )
            continue
        calls.append(ToolCall(tc.id, tc.function.name, args))
    return calls


class LLMClient:
    def __init__(self, cfg: ModelConfig, sdk: Any = None):
        self.cfg = cfg
        # retries are ours (max_retries=0) so backoff never holds the semaphore
        self._sdk = sdk or OpenAI(
            base_url=cfg.base_url, api_key=cfg.api_key, timeout=cfg.timeout_s, max_retries=0
        )

    def _create(self, **kwargs: Any) -> tuple[Any, float]:
        for attempt in range(MAX_RETRIES + 1):
            try:
                # held for one attempt only, so the timeout measures server work, not queueing
                with _SEM:
                    start = time.perf_counter()
                    resp = self._sdk.chat.completions.create(**kwargs)
                    return resp, (time.perf_counter() - start) * 1000
            except RETRYABLE as exc:
                if attempt == MAX_RETRIES:
                    raise
                logger.warning(
                    json.dumps(
                        {"event": "llm_retry", "model": self.cfg.model, "error": type(exc).__name__}
                    )
                )
                time.sleep(2**attempt)
        raise AssertionError("unreachable")

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        *,
        max_tokens: int = 2048,
        temperature: float = 0.0,
        thinking: bool = False,
        response_format: dict[str, Any] | None = None,
        schema: type[BaseModel] | None = None,
        seed: int | None = None,
    ) -> ChatResult:
        model = self.cfg.model
        if schema is not None:
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "schema": schema.model_json_schema(),
                    "strict": True,
                },
            }
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if not thinking and not self.cfg.hosted:
            # qwen3.5 thinks by default and can burn the whole max_tokens on it, returning "";
            # hosted models keep provider defaults (some reject reasoning off, ticket 15)
            kwargs["reasoning_effort"] = "none"
        if seed is not None:
            kwargs["seed"] = seed
        if tools:
            kwargs["tools"] = tools
        if response_format is not None:
            kwargs["response_format"] = response_format

        try:
            resp, latency_ms = self._create(**kwargs)
        except Exception as exc:
            logger.error(
                json.dumps(
                    {"event": "llm_call_failed", "model": model, "error": type(exc).__name__}
                )
            )
            raise

        message = resp.choices[0].message
        finish_reason = resp.choices[0].finish_reason
        input_tokens = resp.usage.prompt_tokens if resp.usage else 0
        output_tokens = resp.usage.completion_tokens if resp.usage else 0
        result = ChatResult(
            text=message.content or "",
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            est_cost_usd=estimate_cost(model, input_tokens, output_tokens),
            tool_calls=_parse_tool_calls(message.tool_calls, model),
        )
        if schema is not None:
            try:
                result.parsed = schema.model_validate_json(result.text)
            except ValidationError:
                logger.warning(
                    json.dumps(
                        {"event": "llm_parse_failed", "model": model, "text": result.text[:200]}
                    )
                )
        logger.info(
            json.dumps(
                {
                    "event": "llm_call",
                    "model": model,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "latency_ms": round(latency_ms, 1),
                    "finish_reason": finish_reason,
                    "est_cost_usd": result.est_cost_usd,
                }
            )
        )
        if finish_reason == "length":
            # ollama drops a tool call cut off mid-way, so this otherwise looks like "no tool call"
            logger.warning(
                json.dumps({"event": "llm_truncated", "model": model, "max_tokens": max_tokens})
            )
        ctx = self.cfg.context_length
        if ctx is not None and input_tokens >= ctx:
            logger.warning(
                json.dumps(
                    {
                        "event": "llm_context_full",
                        "model": model,
                        "input_tokens": input_tokens,
                        "context_length": ctx,
                    }
                )
            )
        return result

    def chat_structured[T: BaseModel](
        self, messages: list[dict], schema: type[T], **kwargs: Any
    ) -> T | None:
        """Output constrained to `schema`; None when the reply does not validate."""
        return self.chat(messages, schema=schema, **kwargs).parsed


def client_for(role: str) -> LLMClient:
    return LLMClient(role_config(role))


def client_for_model(spec: str) -> LLMClient:
    return LLMClient(spec_config(spec))
