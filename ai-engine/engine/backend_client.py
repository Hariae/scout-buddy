"""
engine/backend_client.py
------------------------
Async HTTP client for communicating with the scout-buddy backend REST API.

=============================================================================
DESIGN NOTE: Integration Layer
=============================================================================
This is the integration layer — it translates backend API responses into
engine-internal Pydantic models, and translates engine outputs back into
the format the backend expects.

If the backend API changes (e.g. a field is renamed, a new endpoint is
added), only this file needs updating. None of the parser, matcher, ranker,
or classifier modules know anything about HTTP or the backend schema.

This separation is the "Anti-Corruption Layer" pattern from Domain-Driven
Design: it keeps the engine's internal model clean even if the external API
is messy or evolving.

HTTP client: httpx.AsyncClient
  - httpx is a modern async HTTP library. It is to Python what Axios is to
    Node.js: connection pooling, timeout handling, and automatic JSON parsing.
  - We use a single shared client (created once, closed on shutdown) to
    benefit from connection pooling — no TCP handshake overhead per request.
  - Reference: https://www.python-httpx.org/
=============================================================================
"""

from __future__ import annotations

from typing import Any

import httpx

from engine.config import settings
from engine.logging_config import get_logger
from engine.models.job import JobScore, RawJob
from engine.models.user import UserPreferences

log = get_logger(__name__)

# Default HTTP timeout in seconds. LLM calls take separate time; this governs
# backend API calls only. 10s is generous for a local/staging backend.
_DEFAULT_TIMEOUT = 10.0


class BackendClient:
    """
    Async client for all communication with the scout-buddy backend API.

    Lifecycle: create one instance at startup, close it at shutdown.

    Usage:
        async with BackendClient() as client:
            jobs = await client.fetch_jobs()
    """

    def __init__(self) -> None:
        self._base_url = settings.backend_api_url.rstrip("/")
        self._headers = {
            "X-API-Key": settings.backend_api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # httpx.AsyncClient is connection-pooled — reuse it for all requests.
        self._http = httpx.AsyncClient(
            base_url=self._base_url,
            headers=self._headers,
            timeout=_DEFAULT_TIMEOUT,
        )

    async def __aenter__(self) -> "BackendClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the underlying HTTP client connection pool."""
        await self._http.aclose()

    # ------------------------------------------------------------------
    # Fetch methods
    # ------------------------------------------------------------------

    async def fetch_jobs(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[RawJob]:
        """
        Fetch a page of job records from the backend.

        Args:
            limit:  Maximum number of jobs to return (default 100).
            offset: Pagination offset (default 0).

        Returns:
            List of RawJob models. Empty list on error.
        """
        url = "/api/v1/jobs"
        params = {"limit": limit, "offset": offset}

        try:
            response = await self._http.get(url, params=params)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            log.error(
                "fetch_jobs_http_error",
                status_code=exc.response.status_code,
                url=url,
                error=str(exc),
            )
            return []
        except httpx.RequestError as exc:
            log.error("fetch_jobs_request_error", url=url, error=str(exc))
            return []

        payload: list[dict[str, Any]] = response.json()
        jobs: list[RawJob] = []
        for item in payload:
            try:
                jobs.append(RawJob.model_validate(item))
            except Exception as exc:
                log.warning(
                    "fetch_jobs_parse_error",
                    item_id=item.get("id"),
                    error=str(exc),
                )
        log.info("jobs_fetched", count=len(jobs), limit=limit, offset=offset)
        return jobs

    async def fetch_user_preferences(self, user_id: str) -> UserPreferences | None:
        """
        Fetch the preference profile for a given user.

        Args:
            user_id: The backend user ID.

        Returns:
            UserPreferences model, or None if the user is not found / error.
        """
        url = f"/api/v1/users/{user_id}/preferences"

        try:
            response = await self._http.get(url)
            if response.status_code == 404:
                log.warning("user_preferences_not_found", user_id=user_id)
                return None
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            log.error(
                "fetch_preferences_http_error",
                user_id=user_id,
                status_code=exc.response.status_code,
                error=str(exc),
            )
            return None
        except httpx.RequestError as exc:
            log.error("fetch_preferences_request_error", user_id=user_id, error=str(exc))
            return None

        try:
            prefs = UserPreferences.model_validate(response.json())
        except Exception as exc:
            log.error("fetch_preferences_parse_error", user_id=user_id, error=str(exc))
            return None

        log.info("preferences_fetched", user_id=user_id)
        return prefs

    # ------------------------------------------------------------------
    # Write methods
    # ------------------------------------------------------------------

    async def write_job_scores(self, scores: list[JobScore]) -> bool:
        """
        Write computed job scores back to the backend.

        The backend stores these and exposes them to the frontend so it can
        display a ranked, personalised job feed.

        Args:
            scores: List of JobScore objects to persist.

        Returns:
            True if the write succeeded, False otherwise.
        """
        url = "/api/v1/jobs/scores"
        payload = [score.model_dump(mode="json") for score in scores]

        try:
            response = await self._http.post(url, json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            log.error(
                "write_scores_http_error",
                status_code=exc.response.status_code,
                count=len(scores),
                error=str(exc),
            )
            return False
        except httpx.RequestError as exc:
            log.error("write_scores_request_error", error=str(exc))
            return False

        log.info("scores_written", count=len(scores))
        return True
