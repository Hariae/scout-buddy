from datetime import datetime

from pydantic import BaseModel


class JobCreate(BaseModel):
    """Payload for ingesting a new job posting."""

    external_id: str
    title: str
    company: str
    location: str | None = None
    description: str | None = None
    url: str | None = None
    employment_type: str | None = None
    posted_at: datetime | None = None


class JobOut(BaseModel):
    """Public representation of a job posting."""

    id: int
    external_id: str
    title: str
    company: str
    location: str | None = None
    description: str | None = None
    url: str | None = None
    employment_type: str | None = None
    posted_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class JobListOut(BaseModel):
    """Paginated list of job postings."""

    items: list[JobOut]
    total: int
    limit: int
    offset: int
