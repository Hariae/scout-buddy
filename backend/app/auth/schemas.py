from datetime import datetime

from pydantic import BaseModel, EmailStr, HttpUrl


class UserCreate(BaseModel):
    """Payload used internally when creating a user from LinkedIn profile data."""

    linkedin_id: str
    email: EmailStr | None = None
    full_name: str | None = None
    avatar_url: HttpUrl | None = None
    access_token: str | None = None


class UserOut(BaseModel):
    """Public representation of a user returned by the API."""

    id: int
    linkedin_id: str
    email: str | None = None
    full_name: str | None = None
    avatar_url: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    """JWT access token returned after a successful OAuth callback."""

    access_token: str
    token_type: str = "bearer"
    user: UserOut
