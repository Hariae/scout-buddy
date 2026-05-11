"""
engine/matcher/preference_matcher.py
-------------------------------------

=============================================================================
AI CONCEPT: Semantic Matching vs Keyword Matching
=============================================================================
The naive approach to matching user preferences against a job is keyword
comparison: does the job's skill list contain every skill the user listed?

This breaks in practice because:
  - "SWE" should match "Software Engineer"
  - "Postgres" should match "PostgreSQL"
  - "k8s" should match "Kubernetes"
  - "ML" should match "Machine Learning"
  - A job mentioning "distributed systems" may satisfy "Kafka experience"

An LLM understands all of these because it was trained on text containing
all these synonyms and abbreviations in context.

The matcher sends the user's preferences and the parsed job to the LLM and
asks it to score the match and explain the reasoning. This produces both a
numeric score AND a human-readable explanation the frontend can show to users.

Structured output: the LLM returns JSON that maps directly to MatchResult.
=============================================================================
"""

from __future__ import annotations

import json

from pydantic import ValidationError

from engine.llm.client import LLMClient
from engine.llm.prompts import MATCHER_SYSTEM, MATCHER_USER_TEMPLATE
from engine.logging_config import get_logger
from engine.models.job import ParsedJob
from engine.models.user import MatchResult, UserPreferences

log = get_logger(__name__)

# Fallback MatchResult returned when the LLM call fails entirely.
# Score 0.5 is neutral — we don't want failed matches to sink or inflate rankings.
_FALLBACK_SCORE = 0.5
_FALLBACK_EXPLANATION = "Could not evaluate match due to an internal error."


class PreferenceMatcher:
    """
    Compares a ParsedJob against UserPreferences using the LLM.

    Returns a MatchResult with a 0–1 score, an explanation, and lists of
    matched and missed preference criteria.
    """

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def match(
        self,
        job: ParsedJob,
        preferences: UserPreferences,
    ) -> MatchResult:
        """
        Score how well a single parsed job matches the user's preferences.

        Args:
            job:         The parsed job to evaluate.
            preferences: The user's preference profile.

        Returns:
            MatchResult with score, explanation, and matched/missed criteria.
        """
        # Serialise both models to compact JSON for the prompt.
        # model_dump() converts the Pydantic model to a plain dict; model_dump_json()
        # goes directly to a JSON string — slightly more efficient here.
        preferences_json = preferences.model_dump_json(indent=2)
        parsed_job_json = job.model_dump_json(indent=2)

        user_message = MATCHER_USER_TEMPLATE.format(
            preferences_json=preferences_json,
            parsed_job_json=parsed_job_json,
        )

        try:
            raw_response = await self._llm.complete(
                user_message=user_message,
                system=MATCHER_SYSTEM,
                extra_params={"temperature": 0},
            )
        except Exception as exc:
            log.error("matcher_llm_error", job_id=job.job_id, error=str(exc))
            return MatchResult(
                job_id=job.job_id,
                score=_FALLBACK_SCORE,
                explanation=_FALLBACK_EXPLANATION,
            )

        raw_response = raw_response.strip()

        try:
            data = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            log.error(
                "matcher_json_decode_error",
                job_id=job.job_id,
                error=str(exc),
                raw_response=raw_response[:200],
            )
            return MatchResult(
                job_id=job.job_id,
                score=_FALLBACK_SCORE,
                explanation=_FALLBACK_EXPLANATION,
            )

        data["job_id"] = job.job_id

        try:
            result = MatchResult.model_validate(data)
        except ValidationError as exc:
            log.error("matcher_validation_error", job_id=job.job_id, error=str(exc))
            return MatchResult(
                job_id=job.job_id,
                score=_FALLBACK_SCORE,
                explanation=_FALLBACK_EXPLANATION,
            )

        log.info(
            "job_matched",
            job_id=job.job_id,
            score=result.score,
            matched_count=len(result.matched_criteria),
            missed_count=len(result.missed_criteria),
        )
        return result

    async def match_batch(
        self,
        jobs: list[ParsedJob],
        preferences: UserPreferences,
    ) -> list[MatchResult]:
        """
        Match a list of parsed jobs against the same user preferences.

        Runs sequentially to stay within API rate limits.
        Upgrade to asyncio.gather() if throughput becomes a bottleneck and
        you have rate-limit headroom.

        Args:
            jobs:        All parsed jobs to evaluate.
            preferences: Single user preference profile to match against.

        Returns:
            List of MatchResults in the same order as the input jobs.
        """
        results: list[MatchResult] = []
        for job in jobs:
            result = await self.match(job, preferences)
            results.append(result)
        log.info("batch_match_complete", total=len(jobs))
        return results
