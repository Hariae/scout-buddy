# Backend – Claude Agent Context

## Layered Architecture

```
HTTP Request
     │
     ▼
┌─────────────────────────────────────────────────────┐
│  Router  (app/<domain>/router.py)                   │
│  • Declares HTTP routes and OpenAPI metadata        │
│  • Validates input via Pydantic schemas             │
│  • Injects dependencies (db session, current user)  │
│  • Calls the service; returns response schema       │
└───────────────────────┬─────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────┐
│  Service  (app/<domain>/service.py)                 │
│  • Contains all business and query logic            │
│  • Owns the SQLAlchemy async session                │
│  • May call other services (no circular deps)       │
│  • Raises custom exceptions from app/exceptions.py  │
└───────────────────────┬─────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────┐
│  DB  (SQLAlchemy async engine / session)            │
│  • Models defined in app/<domain>/models.py         │
│  • Session injected via get_db() dependency         │
│  • Schema managed by Alembic migrations             │
└─────────────────────────────────────────────────────┘
```

## What Belongs in Each Layer

| Layer | Owns | Must NOT contain |
|-------|------|-----------------|
| Router | Route definitions, request/response models, dependency injection | Business logic, raw SQL |
| Service | Queries, validation rules, external API calls, JWT minting | FastAPI types (Request/Response), direct DB session creation |
| DB / Models | Table schema, column types, relationships | Any logic beyond column defaults |

## How to Add a New Domain

1. Create `app/<domain>/` with `__init__.py`, `models.py`, `schemas.py`, `service.py`, `router.py`.
2. Define the SQLAlchemy model in `models.py`, inheriting from `app.database.Base`.
3. Write Pydantic input/output schemas in `schemas.py` (`model_config = {"from_attributes": True}` on output schemas).
4. Implement domain logic in `service.py` — accept `AsyncSession` in `__init__`.
5. Declare FastAPI routes in `router.py` — each route should have a docstring with `summary` and `description`.
6. Register the new router in `app/main.py` inside `create_app()`.
7. Import the new model in `alembic/env.py` so autogenerate picks it up.
8. Generate a migration: `alembic revision --autogenerate -m "add <domain> tables"`.
9. Apply: `alembic upgrade head`.

## Platform Extensibility Notes

- **New data source (not LinkedIn):** add a new service in `app/auth/service.py` or a sibling file; re-use `get_or_create_user()`.
- **New AI engine endpoint:** add a route in `app/ai_results/router.py` and a method to `AIResultsService`.
- **Background tasks:** use FastAPI's `BackgroundTasks` or a Celery worker; pass a session factory (not an active session) to workers.
- **Multi-tenancy:** `user_id` FKs are already on every domain model — no structural change needed.

## Environment Setup

```bash
# 1. Create and activate a virtual environment
python -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and fill in environment variables
cp .env.example .env

# 4. Run database migrations
alembic upgrade head

# 5. Start the development server
uvicorn app.main:app --reload --port 8000
```

Interactive docs: http://localhost:8000/docs

## Reference Links

| Topic | URL |
|-------|-----|
| FastAPI | https://fastapi.tiangolo.com/ |
| SQLAlchemy 2.x async | https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html |
| Alembic | https://alembic.sqlalchemy.org/en/latest/ |
| Pydantic Settings | https://docs.pydantic.dev/latest/concepts/pydantic_settings/ |
| python-jose (JWT) | https://python-jose.readthedocs.io/en/latest/ |
| LinkedIn OAuth | https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow |
