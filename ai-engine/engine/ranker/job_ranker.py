"""
engine/ranker/job_ranker.py
---------------------------

=============================================================================
DESIGN NOTE: Why no LLM here?
=============================================================================
Ranking is kept LLM-free intentionally.

Once we have a numeric score for each job (from the matcher), sorting is:
  - Deterministic: same input always produces the same order.
  - Instant:        O(n log n) sort on a list — microseconds, not seconds.
  - Free:           No API calls, no tokens, no cost.

Save LLM calls for where understanding is needed (parsing free text,
evaluating semantic similarity). For sorting numbers, Python's built-in
sort is exactly the right tool.

This also makes ranking easy to test: you can write unit tests with known
scores and assert the exact output order without mocking an LLM.
=============================================================================
"""

from __future__ import annotations

from engine.logging_config import get_logger
from engine.models.job import ParsedJob, RawJob
from engine.models.user import MatchResult

log = get_logger(__name__)


class RankedJob:
    """
    Combines a RawJob, its ParsedJob, and MatchResult into a single
    result object ready for writing scores back to the backend.

    Using a plain class (not Pydantic) here because this object is only
    used internally within the ranker step — it never crosses an API boundary.
    """

    __slots__ = ("raw_job", "parsed_job", "match_result")

    def __init__(
        self,
        raw_job: RawJob,
        parsed_job: ParsedJob,
        match_result: MatchResult,
    ) -> None:
        self.raw_job = raw_job
        self.parsed_job = parsed_job
        self.match_result = match_result

    @property
    def score(self) -> float:
        return self.match_result.score

    def __repr__(self) -> str:
        return (
            f"RankedJob(id={self.raw_job.id!r}, "
            f"title={self.raw_job.title!r}, "
            f"score={self.score:.3f})"
        )


class JobRanker:
    """
    Pure Python ranker — no LLM, no I/O.

    Takes matched jobs and returns them sorted by score (highest first),
    with optional tie-breaking by recency (newer postings win ties).
    """

    @staticmethod
    def rank(
        raw_jobs: list[RawJob],
        parsed_jobs: list[ParsedJob],
        match_results: list[MatchResult],
    ) -> list[RankedJob]:
        """
        Sort jobs by match score descending.

        Inputs are three parallel lists — they must have the same length and
        order. The ranker zips them together, sorts, and returns RankedJob
        instances.

        Args:
            raw_jobs:      Original job records from the backend.
            parsed_jobs:   LLM-extracted structured fields.
            match_results: Per-job match scores and explanations.

        Returns:
            List of RankedJob sorted by score descending (best match first).
        """
        if not (len(raw_jobs) == len(parsed_jobs) == len(match_results)):
            raise ValueError(
                "raw_jobs, parsed_jobs, and match_results must have the same length. "
                f"Got: {len(raw_jobs)}, {len(parsed_jobs)}, {len(match_results)}"
            )

        ranked = [
            RankedJob(raw, parsed, match)
            for raw, parsed, match in zip(raw_jobs, parsed_jobs, match_results)
        ]

        # Primary sort key: score (descending — higher is better).
        # Secondary sort key: posted_at (descending — newer breaks ties).
        # Python's sort is stable, so we sort by secondary key first, then primary.
        ranked.sort(
            key=lambda rj: rj.raw_job.posted_at or "",
            reverse=True,
        )
        ranked.sort(
            key=lambda rj: rj.score,
            reverse=True,
        )

        log.info(
            "jobs_ranked",
            total=len(ranked),
            top_score=ranked[0].score if ranked else None,
            bottom_score=ranked[-1].score if ranked else None,
        )
        return ranked

    @staticmethod
    def top_n(ranked: list[RankedJob], n: int) -> list[RankedJob]:
        """
        Return the top-N ranked jobs.

        Args:
            ranked: Already-sorted list from rank().
            n:      Maximum number of jobs to return.

        Returns:
            First n elements (or all if len(ranked) < n).
        """
        return ranked[:n]
