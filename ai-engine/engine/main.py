"""
engine/main.py
--------------
Entry point for the scout-buddy AI engine.

This module orchestrates the full pipeline as a clear sequence of steps:

  Step 1 — Fetch: Pull raw jobs and user preferences from the backend API.
  Step 2 — Parse: Use the LLM to extract structured fields from each job
            description (skills, seniority, work mode, etc.).
  Step 3 — Match: Score each parsed job against the user's preferences
            using the LLM for semantic matching.
  Step 4 — Classify: Apply user-defined filter labels to each job using a
            hybrid rule/LLM approach.
  Step 5 — Rank:  Sort all jobs by match score (pure Python — no LLM).
  Step 6 — Write: Push the ranked scores back to the backend API.

Run:
    python -m engine.main --user-id <user-id>

Or import and call run_pipeline() from a scheduler / task runner.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime

from engine.backend_client import BackendClient
from engine.classifier.job_classifier import JobClassifier
from engine.llm.client import LLMClient
from engine.logging_config import configure_logging, get_logger
from engine.matcher.preference_matcher import PreferenceMatcher
from engine.models.job import JobScore
from engine.parser.job_parser import JobParser
from engine.ranker.job_ranker import JobRanker

log = get_logger(__name__)


async def run_pipeline(user_id: str, top_n: int = 50) -> None:
    """
    Execute the full job-ranking pipeline for a given user.

    Args:
        user_id: Backend user identifier. Preferences are fetched for this user.
        top_n:   Number of top-ranked jobs to write scores for (default 50).
    """
    pipeline_start = datetime.utcnow()
    log.info("pipeline_started", user_id=user_id, top_n=top_n)

    # Shared LLM client — one connection pool for all modules.
    llm = LLMClient()

    # Individual pipeline components — each is injected the shared LLM client.
    parser = JobParser(llm)
    matcher = PreferenceMatcher(llm)
    classifier = JobClassifier(llm)
    ranker = JobRanker()

    async with BackendClient() as backend:
        # ------------------------------------------------------------------
        # Step 1 — Fetch raw data from the backend
        # ------------------------------------------------------------------
        log.info("step_1_fetch_start")
        raw_jobs = await backend.fetch_jobs(limit=200)
        if not raw_jobs:
            log.warning("no_jobs_fetched", user_id=user_id)
            await llm.close()
            return

        preferences = await backend.fetch_user_preferences(user_id)
        if preferences is None:
            log.error("preferences_not_found", user_id=user_id)
            await llm.close()
            return

        log.info("step_1_fetch_complete", job_count=len(raw_jobs), user_id=user_id)

        # ------------------------------------------------------------------
        # Step 2 — Parse: LLM extracts structured fields from each description
        # ------------------------------------------------------------------
        log.info("step_2_parse_start", job_count=len(raw_jobs))
        parsed_jobs = await parser.parse_batch(raw_jobs)
        log.info("step_2_parse_complete", parsed_count=len(parsed_jobs))

        if not parsed_jobs:
            log.warning("no_jobs_parsed", user_id=user_id)
            await llm.close()
            return

        # Build a lookup from job_id → RawJob so we can correlate results.
        raw_by_id = {rj.id: rj for rj in raw_jobs}

        # ------------------------------------------------------------------
        # Step 3 — Match: LLM scores each parsed job against user preferences
        # ------------------------------------------------------------------
        log.info("step_3_match_start", job_count=len(parsed_jobs))
        match_results = await matcher.match_batch(parsed_jobs, preferences)
        log.info("step_3_match_complete")

        # ------------------------------------------------------------------
        # Step 4 — Classify: apply user-defined labels to each parsed job
        # ------------------------------------------------------------------
        labels = preferences.custom_labels
        job_labels: dict[str, list[str]] = {}

        if labels:
            log.info("step_4_classify_start", label_count=len(labels))
            for pjob in parsed_jobs:
                applied = await classifier.classify(pjob, labels)
                job_labels[pjob.job_id] = applied
            log.info("step_4_classify_complete")
        else:
            log.info("step_4_classify_skipped", reason="no custom labels defined")

        # ------------------------------------------------------------------
        # Step 5 — Rank: sort by score (pure Python, no LLM)
        # ------------------------------------------------------------------
        log.info("step_5_rank_start")

        # Align the three parallel lists — only include jobs that were successfully
        # parsed (some raw_jobs may have failed parsing and were dropped).
        aligned_raw: list = []
        aligned_parsed: list = []
        aligned_matches: list = []

        match_by_id = {mr.job_id: mr for mr in match_results}

        for pjob in parsed_jobs:
            if pjob.job_id in raw_by_id and pjob.job_id in match_by_id:
                aligned_raw.append(raw_by_id[pjob.job_id])
                aligned_parsed.append(pjob)
                aligned_matches.append(match_by_id[pjob.job_id])

        ranked = JobRanker.rank(aligned_raw, aligned_parsed, aligned_matches)
        top_jobs = JobRanker.top_n(ranked, top_n)
        log.info("step_5_rank_complete", ranked_count=len(top_jobs))

        # ------------------------------------------------------------------
        # Step 6 — Write scores back to the backend
        # ------------------------------------------------------------------
        log.info("step_6_write_start", score_count=len(top_jobs))
        scores: list[JobScore] = [
            JobScore(
                job_id=rj.raw_job.id,
                score=rj.score,
                explanation=rj.match_result.explanation,
                matched_criteria=rj.match_result.matched_criteria,
                missed_criteria=rj.match_result.missed_criteria,
                labels=job_labels.get(rj.raw_job.id, []),
            )
            for rj in top_jobs
        ]

        success = await backend.write_job_scores(scores)
        if success:
            log.info("step_6_write_complete", scores_written=len(scores))
        else:
            log.error("step_6_write_failed")

    # Tidy up the LLM connection pool after we're done with the backend context.
    await llm.close()

    elapsed_s = (datetime.utcnow() - pipeline_start).total_seconds()
    log.info(
        "pipeline_complete",
        user_id=user_id,
        elapsed_seconds=round(elapsed_s, 2),
        jobs_scored=len(scores),
    )


def main() -> None:
    """CLI entry point — parse args and kick off the async pipeline."""
    configure_logging()

    parser = argparse.ArgumentParser(
        description="Scout-buddy AI engine: fetch, parse, match, rank, and write job scores."
    )
    parser.add_argument(
        "--user-id",
        required=True,
        help="Backend user ID whose preferences drive the ranking.",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=50,
        help="Number of top-ranked jobs to write scores for (default: 50).",
    )
    args = parser.parse_args()

    try:
        asyncio.run(run_pipeline(user_id=args.user_id, top_n=args.top_n))
    except KeyboardInterrupt:
        log.info("pipeline_interrupted")
        sys.exit(0)
    except Exception as exc:
        log.error("pipeline_unhandled_error", error=str(exc), exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
