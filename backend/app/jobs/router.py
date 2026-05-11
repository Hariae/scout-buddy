from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import Pagination
from app.jobs.schemas import JobListOut, JobOut
from app.jobs.service import JobService

router = APIRouter()


@router.get(
    "",
    response_model=JobListOut,
    summary="List jobs",
    description=(
        "Returns a paginated list of all ingested job postings, "
        "ordered by most recently added. Use `limit` and `offset` for pagination."
    ),
)
async def list_jobs(
    pagination: Pagination,
    db: AsyncSession = Depends(get_db),
) -> JobListOut:
    service = JobService(db)
    return await service.list_jobs(limit=pagination.limit, offset=pagination.offset)


@router.get(
    "/{job_id}",
    response_model=JobOut,
    summary="Get job by ID",
    description="Returns a single job posting by its internal integer ID.",
)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
) -> JobOut:
    service = JobService(db)
    return await service.get_job(job_id)
