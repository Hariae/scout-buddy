# pattern: Service Layer
# why: keeps OAuth logic out of the router; easy to unit-test by injecting a
#      mock httpx client.
# ref: https://fastapi.tiangolo.com/tutorial/bigger-applications/

from datetime import datetime, timedelta, timezone

import httpx
from jose import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.auth.schemas import UserCreate
from app.config import get_settings
from app.exceptions import UpstreamError

_LINKEDIN_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
_LINKEDIN_PROFILE_URL = "https://api.linkedin.com/v2/userinfo"


class LinkedInOAuthService:
    """Handles the LinkedIn OAuth 2.0 PKCE/code flow and user provisioning."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._settings = get_settings()

    async def exchange_code_for_token(self, code: str) -> str:
        """
        Exchange the LinkedIn authorisation code for an access token.

        Returns the raw LinkedIn access token string.
        """
        payload = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self._settings.linkedin_redirect_uri,
            "client_id": self._settings.linkedin_client_id,
            "client_secret": self._settings.linkedin_client_secret,
        }

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(_LINKEDIN_TOKEN_URL, data=payload)

        if resp.status_code != 200:
            raise UpstreamError(f"LinkedIn token exchange failed: {resp.text}")

        return resp.json()["access_token"]

    async def get_linkedin_profile(self, access_token: str) -> dict:
        """
        Fetch the authenticated user's LinkedIn OpenID Connect userinfo.

        Returns a dict with at least: sub, email, name, picture.
        """
        headers = {"Authorization": f"Bearer {access_token}"}

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(_LINKEDIN_PROFILE_URL, headers=headers)

        if resp.status_code != 200:
            raise UpstreamError(f"LinkedIn profile fetch failed: {resp.text}")

        return resp.json()

    async def get_or_create_user(self, profile: dict, access_token: str) -> User:
        """
        Look up an existing user by linkedin_id, or create one from profile data.

        Updates the stored access token on every login.
        """
        linkedin_id: str = profile["sub"]

        result = await self._db.execute(
            select(User).where(User.linkedin_id == linkedin_id)
        )
        user = result.scalar_one_or_none()

        if user is None:
            payload = UserCreate(
                linkedin_id=linkedin_id,
                email=profile.get("email"),
                full_name=profile.get("name"),
                avatar_url=profile.get("picture"),
                access_token=access_token,
            )
            user = User(**payload.model_dump())
            self._db.add(user)
        else:
            user.access_token = access_token
            user.full_name = profile.get("name", user.full_name)
            user.avatar_url = profile.get("picture", user.avatar_url)

        await self._db.commit()
        await self._db.refresh(user)
        return user

    def create_app_jwt(self, user: User) -> str:
        """Mint a signed JWT (HS256) for the given user."""
        settings = self._settings
        now = datetime.now(tz=timezone.utc)
        claims = {
            "sub": str(user.id),
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        }
        return jwt.encode(claims, settings.jwt_secret, algorithm=settings.jwt_algorithm)
