# Shared FastAPI dependencies used across all domains.
# Keeping them here avoids circular imports and makes the injection points easy to find.

from typing import Annotated

from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.exceptions import UnauthorizedError

_bearer_scheme = HTTPBearer(auto_error=False)


# ── Auth dependency ────────────────────────────────────────────────────────────

async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)
    ] = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Validate the Bearer JWT and return the decoded payload.

    Import and use the User model inside the function to avoid a circular import
    at module load time (auth.models → database → dependencies → auth.models).
    """
    if credentials is None:
        raise UnauthorizedError("Bearer token missing")

    settings = get_settings()
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise UnauthorizedError("Invalid or expired token") from exc

    user_id: str | None = payload.get("sub")
    if user_id is None:
        raise UnauthorizedError("Token payload missing 'sub'")

    # Lazy import to break circular dependency
    from app.auth.models import User  # noqa: PLC0415
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedError("User not found")

    return user  # type: ignore[return-value]


# ── Pagination dependency ──────────────────────────────────────────────────────

class PaginationParams:
    """Common limit/offset pagination parameters."""

    def __init__(
        self,
        limit: int = Query(default=20, ge=1, le=100, description="Items per page"),
        offset: int = Query(default=0, ge=0, description="Number of items to skip"),
    ) -> None:
        self.limit = limit
        self.offset = offset


Pagination = Annotated[PaginationParams, Depends(PaginationParams)]
