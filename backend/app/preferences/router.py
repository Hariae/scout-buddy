from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.preferences.schemas import PreferenceCreate, PreferenceOut
from app.preferences.service import PreferenceService

router = APIRouter()


@router.get(
    "",
    response_model=list[PreferenceOut],
    summary="Get user preferences",
    description="Returns all stored preferences for the authenticated user.",
)
async def get_preferences(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PreferenceOut]:
    service = PreferenceService(db)
    return await service.get_preferences(current_user.id)


@router.put(
    "/{key}",
    response_model=PreferenceOut,
    summary="Upsert a preference",
    description=(
        "Create or replace the preference identified by `key` for the authenticated user. "
        "The key is arbitrary — e.g. `desired_role`, `preferred_location`, `min_salary`."
    ),
)
async def upsert_preference(
    key: str,
    body: PreferenceCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PreferenceOut:
    service = PreferenceService(db)
    return await service.upsert_preference(current_user.id, key, body.value)
