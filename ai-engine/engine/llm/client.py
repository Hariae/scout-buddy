"""
engine/llm/client.py
--------------------

=============================================================================
AI CONCEPT: What is an LLM API call?
=============================================================================
A Large Language Model (LLM) like Claude is a neural network trained on
enormous amounts of text. When you make an API call, you send a "prompt" —
a piece of text — and the model returns a completion: the most likely
continuation of that text given its training.

Under the hood, the model works with TOKENS, not characters or words.
A token is roughly 0.75 words (or ~4 characters). "Kubernetes" is 3 tokens;
"is" is 1. You pay per token (input + output) and there's a context window
limit on how many tokens fit in one call.

The Anthropic SDK handles:
  - HTTP transport to api.anthropic.com
  - Authentication via the API key in headers
  - Serialising your message list to the wire format
  - Deserialising the response and exposing usage stats (token counts)

Official getting-started guide: https://docs.anthropic.com/en/api/getting-started
Python SDK reference:           https://github.com/anthropics/anthropic-sdk-python

Model choice — claude-haiku-4-5-20251001:
  Haiku is Claude's fastest, cheapest model. At the time of writing it is
  ~25× cheaper per token than Opus. For high-volume tasks (parsing hundreds
  of job descriptions) Haiku is almost always the right pick. Upgrade to
  Sonnet/Opus only when you can measure a quality improvement that justifies
  the cost.

  Model pricing reference: https://anthropic.com/pricing#api
=============================================================================

RETRY STRATEGY (via tenacity):
  LLM APIs return HTTP 429 (rate-limit) or transient 529 (overloaded) errors.
  tenacity.retry implements exponential backoff: wait 1s, then 2s, then 4s,
  etc. — up to a configurable limit. This is safer than a fixed sleep and
  avoids thundering-herd retries when many engine instances run in parallel.
  Reference: https://tenacity.readthedocs.io/en/latest/

OBSERVABILITY:
  Every call logs prompt_tokens, completion_tokens, latency_ms, and model.
  This is essential for cost tracking — $0.001 per call × 10 000 calls/day
  = $10/day. Structured logs let you aggregate this in any log platform.
=============================================================================
"""

from __future__ import annotations

import time
from typing import Any

import anthropic
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from engine.config import settings
from engine.logging_config import get_logger

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Retry decorator
# ---------------------------------------------------------------------------
# Retry up to 4 times on RateLimitError or APIStatusError (covers 429 + 529).
# Wait: 1s → 2s → 4s → 8s between attempts (exponential backoff).
_llm_retry = retry(
    retry=retry_if_exception_type(
        (anthropic.RateLimitError, anthropic.APIStatusError)
    ),
    wait=wait_exponential(multiplier=1, min=1, max=30),
    stop=stop_after_attempt(4),
    reraise=True,
)


class LLMClient:
    """
    Thin wrapper around the Anthropic Python SDK.

    Responsibilities:
    - Hold one shared Anthropic client (connection-pooled via httpx internally).
    - Apply retry logic transparently to every call.
    - Log token usage and latency for every call.

    Usage:
        client = LLMClient()
        response_text = await client.complete(
            system="You are a job data extractor.",
            user_message="Extract skills from: ...",
        )
    """

    def __init__(self) -> None:
        # The SDK picks up ANTHROPIC_API_KEY from the environment automatically,
        # but we pass it explicitly so errors are obvious if the config is wrong.
        self._client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        self._model = settings.llm_model
        self._max_tokens = settings.llm_max_tokens

    @_llm_retry
    async def complete(
        self,
        user_message: str,
        system: str = "",
        extra_params: dict[str, Any] | None = None,
    ) -> str:
        """
        Send a single user message (with an optional system prompt) to the LLM
        and return the text response.

        Args:
            user_message: The main query / instruction for this call.
            system:        System-level context that shapes the model's persona
                           or output format. Applied to every turn.
            extra_params:  Any additional kwargs forwarded to the SDK
                           (e.g. {"temperature": 0} for deterministic output).

        Returns:
            The model's text response as a plain string.

        Raises:
            anthropic.APIError: On unrecoverable API errors after retries.
        """
        t_start = time.monotonic()

        kwargs: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": [{"role": "user", "content": user_message}],
        }
        if system:
            kwargs["system"] = system
        if extra_params:
            kwargs.update(extra_params)

        # The actual HTTP call — async so the event loop is free while waiting.
        message = await self._client.messages.create(**kwargs)

        latency_ms = int((time.monotonic() - t_start) * 1000)

        # Log structured event — every field is queryable in production.
        log.info(
            "llm_call_completed",
            model=self._model,
            prompt_tokens=message.usage.input_tokens,
            completion_tokens=message.usage.output_tokens,
            latency_ms=latency_ms,
            stop_reason=message.stop_reason,
        )

        # The SDK returns a list of content blocks; we always expect a single
        # text block for our use-case.
        return message.content[0].text  # type: ignore[union-attr]

    async def close(self) -> None:
        """Close the underlying HTTP client. Call when the engine shuts down."""
        await self._client.close()
