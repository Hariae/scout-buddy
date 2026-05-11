"""
engine/models/user.py
---------------------
Pydantic v2 models for user preferences and per-job match results.

UserPreferences — what the user told us they want in a job.
MatchResult     — how well one job aligns with those preferences.

These models are the contract between the backend_client (which fetches prefs
from the API) and the matcher (which does the comparison). Keeping them in a
shared models module means both sides agree on shape without tight coupling.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class UserPreferences(BaseModel):
    """
    Structured representation of a user's job search preferences.
    The backend stores these; the engine reads them to drive matching.
    """

    user_id: str = Field(..., description="User identifier from the backend")

    # Skills the user wants to use — matched against ParsedJob.skills.
    desired_skills: list[str] = Field(
        default_factory=list,
        description=(
            "Skills the user wants to use at work "
            "(e.g. ['Python', 'Kubernetes', 'PostgreSQL'])"
        ),
    )

    # Skills the user explicitly wants to avoid (e.g. ["PHP", "legacy COBOL"]).
    excluded_skills: list[str] = Field(
        default_factory=list,
        description="Technologies the user does not want in a role",
    )

    # Acceptable seniority levels — a senior engineer may also want staff roles.
    preferred_seniority: list[str] = Field(
        default_factory=list,
        description=(
            "Acceptable seniority levels "
            "(e.g. ['senior', 'staff', 'principal'])"
        ),
    )

    # Preferred work modes — a user can accept multiple (e.g. both remote and hybrid).
    preferred_work_modes: list[Literal["remote", "hybrid", "onsite", "unknown"]] = Field(
        default_factory=list,
        description="Acceptable work modes",
    )

    # If True, the user only wants jobs that disclose salary.
    require_salary: bool = Field(
        default=False,
        description="If True, filter out jobs with no salary information",
    )

    # Minimum years of experience threshold — used inversely: skip over-qualified postings.
    min_years_experience: int | None = Field(
        default=None,
        description="Minimum years required by the posting (None = no constraint)",
    )
    max_years_experience: int | None = Field(
        default=None,
        description="Maximum years required — avoids over-qualified rejections",
    )

    # Free-text user bio / desired role description sent to the LLM for semantic matching.
    bio: str = Field(
        default="",
        description=(
            "Free-text description of the user's background and goals. "
            "Used by the LLM matcher for semantic alignment beyond keyword matching."
        ),
    )

    # Optional list of user-defined filter labels to classify jobs against.
    custom_labels: list[str] = Field(
        default_factory=list,
        description=(
            "Custom filter labels the user defined "
            "(e.g. ['startup', 'fintech', 'open-source-friendly'])"
        ),
    )


class MatchResult(BaseModel):
    """
    The output of matching a single ParsedJob against UserPreferences.

    Produced by engine/matcher/preference_matcher.py and consumed by
    engine/ranker/job_ranker.py to produce a final ordered list.
    """

    job_id: str = Field(..., description="ID of the job that was matched")

    # Normalised match quality between 0.0 and 1.0.
    # 1.0 means every preference criterion was met; 0.0 means none were.
    score: float = Field(..., ge=0.0, le=1.0, description="Overall match quality score")

    # Plain-English explanation produced by the LLM — shown to the user.
    explanation: str = Field(
        default="",
        description="Why this job scored as it did, in the user's own context",
    )

    # Which criteria the job satisfied (for UI display / debugging).
    matched_criteria: list[str] = Field(
        default_factory=list,
        description="Preference criteria this job met",
    )

    # Which criteria the job failed (helps users refine preferences).
    missed_criteria: list[str] = Field(
        default_factory=list,
        description="Preference criteria this job did not meet",
    )
