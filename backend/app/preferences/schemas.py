from datetime import datetime

from pydantic import BaseModel


class PreferenceCreate(BaseModel):
    """Payload to create or replace a preference value."""

    value: str


class PreferenceOut(BaseModel):
    """Public representation of a user preference."""

    id: int
    user_id: int
    key: str
    value: str
    updated_at: datetime

    model_config = {"from_attributes": True}
