# pattern: Service Layer
# why: isolates query logic from HTTP concerns; services are reusable by
#      other services (e.g. ai_results can call JobService).
# ref: https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.models import Job
from app.jobs.schemas import JobCreate, JobListOut, JobOut
from app.exceptions import NotFoundError


class JobService:
    """CRUD and ingestion operations for job postings."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def list_jobs(self, limit: int = 20, offset: int = 0) -> JobListOut:
        """Return a paginated list of all jobs ordered by most recently created."""
        count_result = await self._db.execute(select(func.count()).select_from(Job))
        total: int = count_result.scalar_one()

        result = await self._db.execute(
            select(Job).order_by(Job.created_at.desc()).limit(limit).offset(offset)
        )
        items = [JobOut.model_validate(row) for row in result.scalars().all()]

        return JobListOut(items=items, total=total, limit=limit, offset=offset)

    async def get_job(self, job_id: int) -> JobOut:
        """Fetch a single job by primary key; raises NotFoundError if missing."""
        result = await self._db.execute(select(Job).where(Job.id == job_id))
        job = result.scalar_one_or_none()
        if job is None:
            raise NotFoundError(f"Job {job_id} not found")
        return JobOut.model_validate(job)

    async def ingest_jobs(self, payloads: list[JobCreate]) -> list[JobOut]:
        """
        Bulk-upsert job postings.

        Uses external_id for deduplication: existing jobs are updated,
        new ones are inserted.
        """
        results: list[JobOut] = []

        for payload in payloads:
            existing = await self._db.execute(
                select(Job).where(Job.external_id == payload.external_id)
            )
            job = existing.scalar_one_or_none()

            if job is None:
                job = Job(**payload.model_dump())
                self._db.add(job)
            else:
                for field, value in payload.model_dump(exclude={"external_id"}).items():
                    setattr(job, field, value)

        await self._db.commit()

        # Re-fetch to pick up server-side defaults (created_at, id)
        for payload in payloads:
            re_fetch = await self._db.execute(
                select(Job).where(Job.external_id == payload.external_id)
            )
            job = re_fetch.scalar_one()
            results.append(JobOut.model_validate(job))

        return results
