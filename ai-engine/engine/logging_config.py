"""
engine/logging_config.py
------------------------
Structured JSON logging setup using structlog.

Why structured logging?
-----------------------
Structured logging (JSON lines) is preferred over print() because log
aggregators (Datadog, CloudWatch, Grafana Loki, etc.) can parse and filter it.
Each LLM call emits a log event with prompt_tokens, completion_tokens,
latency_ms, and model — essential for cost tracking and debugging.

With plain print():
  "Parsed job for Senior Engineer at Stripe in 1.2s"
  ^^ impossible to filter/aggregate programmatically

With structlog JSON:
  {"event": "llm_call", "model": "claude-haiku-4-5-20251001",
   "prompt_tokens": 312, "completion_tokens": 88, "latency_ms": 843}
  ^^ easy to alert on when completion_tokens spikes, or latency_ms > 2000

Reference: https://www.structlog.org/en/stable/getting-started.html
"""

import logging
import sys

import structlog

from engine.config import settings


def configure_logging() -> None:
    """
    Call once at application startup (in engine/main.py) before any log calls.
    Sets up structlog to emit JSON lines to stdout.
    """
    # Map our LOG_LEVEL string to a stdlib level integer.
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Configure stdlib logging — structlog piggybacks on it.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # structlog processor chain:
    # Each processor receives the log record and transforms it before the next.
    # The final processor serialises to JSON.
    structlog.configure(
        processors=[
            # Add log level string ("info", "error", etc.) to each record.
            structlog.stdlib.add_log_level,
            # Add ISO 8601 timestamp.
            structlog.processors.TimeStamper(fmt="iso"),
            # If an exception is bound, format its traceback.
            structlog.processors.format_exc_info,
            # Render the final dict as a compact JSON line.
            structlog.processors.JSONRenderer(),
        ],
        # Use stdlib logging as the underlying output mechanism.
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """
    Return a named structlog logger.

    Usage:
        log = get_logger(__name__)
        log.info("job_parsed", job_id="abc123", skills_found=5)
    """
    return structlog.get_logger(name)  # type: ignore[return-value]
