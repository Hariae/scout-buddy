"""
engine/models/job.py
--------------------
Pydantic v2 models representing job data at three stages of the pipeline:

  RawJob      — data as it arrives from the backend API (unprocessed)
  ParsedJob   — structured fields extracted by the LLM parser
  JobScore    — ranking score written back to the backend

Why Pydantic for inter-module contracts?
-----------------------------------------
Pydantic models act as typed DTOs (Data Transfer Objects). When a function
returns a ParsedJob, every caller knows exactly what fields exist and what
types they have — no guessing, no KeyError surprises. Pydantic v2 also
validates data on construction, so bugs surface at the boundary rather than
deep inside business logic.

Reference: https://docs.pydantic.dev/latest/concepts/models/
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RawJob(BaseModel):
    """
    A job record as returned by the backend REST API.
    Field names mirror the backend JSON response; update here if the API changes.
    """

    id: str = Field(..., description="Unique job identifier from the backend")
    title: str = Field(..., description="Job title as posted by the employer")
    company: str = Field(..., description="Company name")
    description: str = Field(..., description="Full job description text (can be long)")
    location: str = Field(default="", description="Location string from the posting")
    posted_at: datetime | None = Field(
        default=None, description="When the job was posted; None if not available"
    )
    source_url: str = Field(default="", description="Original URL of the job posting")

    # Raw salary string (e.g. "$120k–$150k/yr", "Competitive") — not yet normalised.
    salary_raw: str = Field(default="", description="Salary text as scraped; may be empty")


class ParsedJob(BaseModel):
    """
    Structured fields extracted from RawJob.description by the LLM parser.

    This is the output of structured extraction — the LLM reads the free-text
    description and fills in typed fields. Think of it like a smart regex that
    understands context.
    """

    # The ID links back to the originating RawJob.
    job_id: str = Field(..., description="ID of the RawJob this was parsed from")

    # List of technical skills and tools mentioned (e.g. ["Python", "Kubernetes", "SQL"]).
    skills: list[str] = Field(
        default_factory=list,
        description="Technical skills and tools mentioned in the description",
    )

    # Seniority level as a normalised string — the LLM maps various phrasings to these.
    seniority: str = Field(
        default="unknown",
        description=(
            "Seniority level: 'junior' | 'mid' | 'senior' | 'staff' | 'principal' | 'unknown'"
        ),
    )

    # Years of experience requirement (None if not stated explicitly).
    years_experience: int | None = Field(
        default=None,
        description="Required years of experience, or None if not mentioned",
    )

    # Work mode — extracted from phrases like "100% remote", "hybrid 3 days/week", "on-site".
    work_mode: Literal["remote", "hybrid", "onsite", "unknown"] = Field(
        default="unknown",
        description="Work mode derived from the description",
    )

    # True if a concrete salary range or figure is mentioned in the description.
    has_salary: bool = Field(
        default=False,
        description="Whether the description includes salary information",
    )


class JobScore(BaseModel):
    """
    The ranking score written back to the backend after matching + ranking.
    The backend stores this and exposes it to the frontend for ordered job feeds.
    """

    job_id: str = Field(..., description="ID of the job this score applies to")

    # Normalised match score between 0.0 (no match) and 1.0 (perfect match).
    score: float = Field(..., ge=0.0, le=1.0, description="Match score 0–1")

    # Human-readable explanation of why this job ranked where it did.
    explanation: str = Field(
        default="",
        description="Plain-English explanation of the score for the user",
    )

    # Which user preference criteria were satisfied.
    matched_criteria: list[str] = Field(
        default_factory=list,
        description="Preference criteria this job satisfied",
    )

    # Which criteria were not met.
    missed_criteria: list[str] = Field(
        default_factory=list,
        description="Preference criteria this job did not satisfy",
    )

    # Applied classifier labels (e.g. ["remote", "senior", "high-salary"]).
    labels: list[str] = Field(
        default_factory=list,
        description="Classifier labels applied to this job",
    )

    scored_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="UTC timestamp when the score was computed",
    )
