"""
engine/parser/job_parser.py
---------------------------

=============================================================================
AI CONCEPT: Structured Extraction
=============================================================================
Structured extraction means: give the LLM unstructured text (a job
description) and ask it to fill a typed schema (ParsedJob).

The LLM acts like a smart regex that understands context:
  - A regex for "years of experience" breaks on "five or more years" or
    "5+ yrs exp". The LLM handles all of these.
  - A regex for work mode breaks on "occasional travel required" vs
    "fully distributed team". The LLM understands the nuance.

The trick is to instruct the model to return JSON, then parse that JSON into
a Pydantic model. If the model returns invalid JSON or wrong field types,
we catch the error and log it.

This is also called "tool use" or "function calling" in some LLM APIs —
the model fills in the arguments of a function rather than generating prose.
Reference: https://docs.anthropic.com/en/docs/build-with-claude/tool-use

Output contract: ParsedJob (see engine/models/job.py)
=============================================================================
"""

from __future__ import annotations

import json

from pydantic import ValidationError

from engine.llm.client import LLMClient
from engine.llm.prompts import JOB_PARSER_SYSTEM, JOB_PARSER_USER_TEMPLATE
from engine.logging_config import get_logger
from engine.models.job import ParsedJob, RawJob

log = get_logger(__name__)


class JobParser:
    """
    Uses the LLM to extract structured fields from a raw job description.

    One LLMClient instance is injected (dependency injection) so the same
    connection-pooled client is reused across all parser calls rather than
    creating a new HTTP client per call.
    """

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def parse(self, job: RawJob) -> ParsedJob | None:
        """
        Parse a single RawJob into a ParsedJob.

        Returns None if the LLM output cannot be parsed — callers should
        skip or flag those jobs rather than crashing the pipeline.

        Args:
            job: A raw job record fetched from the backend.

        Returns:
            ParsedJob on success, None on parse/validation failure.
        """
        # Truncate very long descriptions to avoid hitting token limits.
        # 4 000 characters ≈ ~1 000 tokens — well within Haiku's context window.
        description = job.description[:4_000]

        user_message = JOB_PARSER_USER_TEMPLATE.format(description=description)

        try:
            raw_response = await self._llm.complete(
                user_message=user_message,
                system=JOB_PARSER_SYSTEM,
                # temperature=0 makes the output deterministic — important for
                # extraction tasks where we want consistent, not creative, answers.
                extra_params={"temperature": 0},
            )
        except Exception as exc:
            log.error("job_parser_llm_error", job_id=job.id, error=str(exc))
            return None

        # The LLM should return pure JSON. Strip any stray whitespace.
        raw_response = raw_response.strip()

        try:
            data = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            log.error(
                "job_parser_json_decode_error",
                job_id=job.id,
                error=str(exc),
                raw_response=raw_response[:200],  # truncate for log readability
            )
            return None

        # Inject the job_id before validating — the LLM doesn't know about it.
        data["job_id"] = job.id

        try:
            parsed = ParsedJob.model_validate(data)
        except ValidationError as exc:
            log.error("job_parser_validation_error", job_id=job.id, error=str(exc))
            return None

        log.info(
            "job_parsed",
            job_id=job.id,
            seniority=parsed.seniority,
            work_mode=parsed.work_mode,
            skills_count=len(parsed.skills),
            has_salary=parsed.has_salary,
        )
        return parsed

    async def parse_batch(self, jobs: list[RawJob]) -> list[ParsedJob]:
        """
        Parse a list of RawJobs, skipping any that fail.

        For now this is a sequential loop. If latency becomes a bottleneck,
        replace with asyncio.gather() to fire all LLM calls concurrently —
        but be mindful of rate limits (Haiku allows ~50 req/min on free tier).

        Args:
            jobs: List of raw job records from the backend.

        Returns:
            List of successfully parsed jobs (may be shorter than input).
        """
        results: list[ParsedJob] = []
        for job in jobs:
            parsed = await self.parse(job)
            if parsed is not None:
                results.append(parsed)
        log.info(
            "batch_parse_complete",
            total=len(jobs),
            parsed=len(results),
            failed=len(jobs) - len(results),
        )
        return results
