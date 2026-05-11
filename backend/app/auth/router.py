from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.schemas import TokenOut, UserOut
from app.auth.service import LinkedInOAuthService
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user

router = APIRouter()

_LINKEDIN_AUTH_BASE = "https://www.linkedin.com/oauth/v2/authorization"
_LINKEDIN_SCOPES = "openid profile email"


@router.get(
    "/auth/linkedin/login",
    summary="Initiate LinkedIn OAuth flow",
    description=(
        "Redirects the browser to LinkedIn's authorisation endpoint. "
        "LinkedIn will redirect back to /auth/linkedin/callback with a `code` parameter."
    ),
    response_class=RedirectResponse,
    status_code=302,
)
async def linkedin_login() -> RedirectResponse:
    settings = get_settings()
    url = (
        f"{_LINKEDIN_AUTH_BASE}"
        f"?response_type=code"
        f"&client_id={settings.linkedin_client_id}"
        f"&redirect_uri={settings.linkedin_redirect_uri}"
        f"&scope={_LINKEDIN_SCOPES.replace(' ', '%20')}"
    )
    return RedirectResponse(url=url)


@router.get(
    "/auth/linkedin/callback",
    response_model=TokenOut,
    summary="LinkedIn OAuth callback",
    description=(
        "Receives the authorisation code from LinkedIn, exchanges it for an access token, "
        "fetches the user's profile, upserts the user record, and returns a signed JWT."
    ),
)
async def linkedin_callback(
    code: str,
    db: AsyncSession = Depends(get_db),
) -> TokenOut:
    service = LinkedInOAuthService(db)
    linkedin_token = await service.exchange_code_for_token(code)
    profile = await service.get_linkedin_profile(linkedin_token)
    user = await service.get_or_create_user(profile, linkedin_token)
    app_token = service.create_app_jwt(user)
    return TokenOut(access_token=app_token, user=UserOut.model_validate(user))


@router.get(
    "/auth/me",
    response_model=UserOut,
    summary="Current user",
    description="Returns the profile of the currently authenticated user.",
)
async def get_me(current_user=Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)
