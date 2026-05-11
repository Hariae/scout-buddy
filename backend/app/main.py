# pattern: Application Factory
# why: isolates app construction from module import so tests can create fresh
#      instances without side-effects, and makes lifespan management explicit.
# ref: https://fastapi.tiangolo.com/advanced/events/

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Startup / shutdown lifecycle.

    On startup: ensure all tables exist (dev convenience — use Alembic for prod).
    On shutdown: dispose the connection pool cleanly.
    """
    # Import all models so their metadata is registered before create_all
    import app.auth.models  # noqa: F401
    import app.jobs.models  # noqa: F401
    import app.preferences.models  # noqa: F401
    import app.ai_results.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield

    await engine.dispose()


def create_app() -> FastAPI:
    """Construct and return the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title="Scout-buddy API",
        description="LinkedIn-powered job search assistant backend.",
        version="0.1.0",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],  # frontend dev server
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    from app.auth.router import router as auth_router
    from app.jobs.router import router as jobs_router
    from app.preferences.router import router as preferences_router
    from app.ai_results.router import router as ai_results_router

    app.include_router(auth_router, tags=["auth"])
    app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
    app.include_router(preferences_router, prefix="/preferences", tags=["preferences"])
    app.include_router(ai_results_router, prefix="/ai", tags=["ai"])

    return app


app = create_app()
