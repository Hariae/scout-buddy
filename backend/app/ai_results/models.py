from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class JobScore(Base):
    """
    AI-generated relevance score for a (user, job) pair.

    Written by the ai-engine service via POST /ai/scores.
    Read by the backend to serve ranked job feeds.
    """

    __tablename__ = "job_scores"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_job_score_user_job"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), index=True
    )
    # Normalised score in [0.0, 1.0]; higher = more relevant
    score: Mapped[float] = mapped_column(Float, nullable=False)
    # Optional explanation produced by the LLM
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    scored_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
