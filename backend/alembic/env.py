# pattern: Alembic async migration environment
# why: SQLAlchemy 2.x async engines cannot be used with Alembic's synchronous
#      run_migrations_online() directly; we must use AsyncEngine.connect() inside
#      an asyncio.run() call.
# ref: https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

# Import the shared Base so all model metadata is registered
from app.database import Base
from app.config import get_settings

# Import models to ensure they are registered on Base.metadata before autogenerate
import app.auth.models  # noqa: F401
import app.jobs.models  # noqa: F401
import app.preferences.models  # noqa: F401
import app.ai_results.models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (no DB connection needed, just SQL output)."""
    settings = get_settings()
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode using an async engine."""
    settings = get_settings()
    connectable = create_async_engine(settings.database_url)

    async with connectable.connect() as connection:
        await connection.run_sync(
            lambda sync_conn: context.configure(
                connection=sync_conn,
                target_metadata=target_metadata,
            )
        )
        await connection.run_sync(lambda _: context.run_migrations())

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
