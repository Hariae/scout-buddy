"""
engine/config.py
----------------
Application configuration loaded from environment variables / .env file.

Pattern: Pydantic Settings
Reference: https://docs.pydantic.dev/latest/concepts/pydantic_settings/

Pydantic Settings works exactly like a regular Pydantic model, but it also
reads values from the environment (and optionally a .env file) automatically.
Declare a field with its type — Pydantic will find the matching env var,
coerce the string to the right Python type, and raise a clear error if
something required is missing. No more scattered os.getenv() calls.

Usage:
    from engine.config import settings
    print(settings.anthropic_api_key)
"""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Anthropic API key — required; no default so startup fails loudly if missing.
    anthropic_api_key: str = Field(..., description="Anthropic API key for LLM calls")

    # Backend service coordinates
    backend_api_url: str = Field(
        default="http://localhost:8000",
        description="Base URL of the scout-buddy backend REST API",
    )
    backend_api_key: str = Field(
        default="change-me",
        description="API key sent in X-API-Key header to the backend",
    )

    # Logging
    log_level: str = Field(
        default="INFO",
        description="Log level: DEBUG | INFO | WARNING | ERROR",
    )

    # LLM model to use — claude-haiku-4-5-20251001 is the fastest and cheapest Claude model.
    # Use it for high-volume parsing/classification tasks. Switch to Sonnet/Opus only when
    # quality clearly improves task outcomes.
    llm_model: str = Field(
        default="claude-haiku-4-5-20251001",
        description="Anthropic model ID used for all LLM calls",
    )

    # Maximum tokens the LLM can return in a single response.
    # Haiku's context window is 200k tokens; this cap prevents runaway responses.
    llm_max_tokens: int = Field(
        default=1024,
        description="Max output tokens per LLM call",
    )

    model_config = SettingsConfigDict(
        # Look for a .env file in the current working directory.
        env_file=".env",
        env_file_encoding="utf-8",
        # Field names are case-insensitive vs env var names.
        case_sensitive=False,
    )


# Singleton — import `settings` anywhere in the engine.
settings = Settings()  # type: ignore[call-arg]
