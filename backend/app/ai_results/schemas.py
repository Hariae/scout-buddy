from datetime import datetime

from pydantic import BaseModel, Field

from app.jobs.schemas import JobOut


class JobScoreCreate(BaseModel):
    """Payload written by the ai-engine for a single (user, job) score."""

    user_id: int
    job_id: int
    score: float = Field(..., ge=0.0, le=1.0, description="Relevance score in [0, 1]")
    rationale: str | None = None


class JobScoreOut(BaseModel):
    """Public representation of an AI-generated job score."""

    id: int
    user_id: int
    job_id: int
    score: float
    rationale: str | None = None
    scored_at: datetime

    model_config = {"from_attributes": True}


class RankedJobOut(BaseModel):
    """A job augmented with its AI relevance score, for the ranked feed."""

    job: JobOut
    score: float
    rationale: str | None = None
