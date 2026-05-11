# pattern: Service Layer
# why: preference upsert logic is non-trivial (SELECT then INSERT or UPDATE);
#      keeping it out of the router makes it testable and reusable.

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.preferences.models import UserPreference
from app.preferences.schemas import PreferenceOut


class PreferenceService:
    """Read and upsert user preferences."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def get_preferences(self, user_id: int) -> list[PreferenceOut]:
        """Return all preferences for the given user."""
        result = await self._db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        return [PreferenceOut.model_validate(row) for row in result.scalars().all()]

    async def upsert_preference(
        self, user_id: int, key: str, value: str
    ) -> PreferenceOut:
        """
        Create or replace the preference identified by (user_id, key).

        Returns the updated preference record.
        """
        result = await self._db.execute(
            select(UserPreference).where(
                UserPreference.user_id == user_id,
                UserPreference.key == key,
            )
        )
        pref = result.scalar_one_or_none()

        if pref is None:
            pref = UserPreference(user_id=user_id, key=key, value=value)
            self._db.add(pref)
        else:
            pref.value = value

        await self._db.commit()
        await self._db.refresh(pref)
        return PreferenceOut.model_validate(pref)
