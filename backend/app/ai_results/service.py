# pattern: Service Layer
# why: the ai-engine writes scores through this service so the backend stays
#      the single authoritative data hub — the ai-engine never touches the DB
#      directly.

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_results.models import JobScore
from app.ai_results.schemas import JobScoreCreate, JobScoreOut, RankedJobOut
from app.jobs.models import Job
from app.jobs.schemas import JobOut


class AIResultsService:
    """Persist AI scores and serve ranked job feeds."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def write_scores(self, payloads: list[JobScoreCreate]) -> list[JobScoreOut]:
        """
        Bulk-upsert (user, job) scores from the ai-engine.

        Existing scores for the same (user_id, job_id) pair are overwritten.
        """
        for payload in payloads:
            result = await self._db.execute(
                select(JobScore).where(
                    JobScore.user_id == payload.user_id,
                    JobScore.job_id == payload.job_id,
                )
            )
            score_row = result.scalar_one_or_none()

            if score_row is None:
                score_row = JobScore(**payload.model_dump())
                self._db.add(score_row)
            else:
                score_row.score = payload.score
                score_row.rationale = payload.rationale

        await self._db.commit()

        # Re-fetch all updated rows
        out: list[JobScoreOut] = []
        for payload in payloads:
            re_fetch = await self._db.execute(
                select(JobScore).where(
                    JobScore.user_id == payload.user_id,
                    JobScore.job_id == payload.job_id,
                )
            )
            out.append(JobScoreOut.model_validate(re_fetch.scalar_one()))
        return out

    async def get_ranked_jobs(
        self, user_id: int, limit: int = 20, offset: int = 0
    ) -> list[RankedJobOut]:
        """
        Return jobs ranked by AI score for the given user, highest score first.

        Joins job_scores → jobs to avoid an N+1 query.
        """
        result = await self._db.execute(
            select(JobScore, Job)
            .join(Job, Job.id == JobScore.job_id)
            .where(JobScore.user_id == user_id)
            .order_by(JobScore.score.desc())
            .limit(limit)
            .offset(offset)
        )

        rows = result.all()
        return [
            RankedJobOut(
                job=JobOut.model_validate(job),
                score=score_row.score,
                rationale=score_row.rationale,
            )
            for score_row, job in rows
        ]
