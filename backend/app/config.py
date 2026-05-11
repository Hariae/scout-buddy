# pattern: Pydantic Settings
# why: centralises all env-var reading behind a validated, typed object — avoids scattered
#      os.getenv() calls and surfaces misconfiguration at startup rather than at runtime.
# ref: https://docs.pydantic.dev/latest/concepts/pydantic_settings/

from functools import lru_cache

from pydantic import AnyHttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings loaded from environment variables / .env file."""

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str  # postgresql+asyncpg://...

    # ── LinkedIn OAuth ────────────────────────────────────────────────────────
    linkedin_client_id: str
    linkedin_client_secret: str
    linkedin_redirect_uri: str

    # ── Auth ──────────────────────────────────────────────────────────────────
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24  # 24 hours

    # ── AI Engine ─────────────────────────────────────────────────────────────
    ai_engine_url: AnyHttpUrl = "http://localhost:8001"  # type: ignore[assignment]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (constructed once per process)."""
    return Settings()  # type: ignore[call-arg]
