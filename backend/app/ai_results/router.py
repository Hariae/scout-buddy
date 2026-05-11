from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_results.schemas import JobScoreCreate, JobScoreOut, RankedJobOut
from app.ai_results.service import AIResultsService
from app.database import get_db
from app.dependencies import Pagination, get_current_user

router = APIRouter()


@router.post(
    "/scores",
    response_model=list[JobScoreOut],
    summary="Write AI job scores",
    description=(
        "Called by the ai-engine to persist relevance scores for (user, job) pairs. "
        "Existing scores for the same pair are overwritten. "
        "No end-user auth required — secure this endpoint at the network layer in production."
    ),
)
async def write_scores(
    payloads: list[JobScoreCreate],
    db: AsyncSession = Depends(get_db),
) -> list[JobScoreOut]:
    service = AIResultsService(db)
    return await service.write_scores(payloads)


@router.get(
    "/ranked-jobs",
    response_model=list[RankedJobOut],
    summary="Get AI-ranked jobs for current user",
    description=(
        "Returns jobs ranked by the ai-engine's relevance score for the authenticated user, "
        "highest score first. Only jobs that have been scored are returned."
    ),
)
async def get_ranked_jobs(
    pagination: Pagination,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RankedJobOut]:
    service = AIResultsService(db)
    return await service.get_ranked_jobs(
        user_id=current_user.id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
