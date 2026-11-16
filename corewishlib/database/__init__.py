from corewishlib.database.session import (
    create_db_session,
    create_session_factory,
    dispose_engines,
    get_engine,
    session_scope,
)
from corewishlib.database.migrations import (
    MigrationConfig,
    create_alembic_config,
    create_migration,
    downgrade_database,
    upgrade_database,
)
from corewishlib.database.repository_base import RepositoryBase
from corewishlib.database.seeding import SeederRegistry
from corewishlib.database.model_base import (
    Base, BaseModel, TimestampMixin, SoftDeleteMixin, RetryMixin, StatusMixin,
)

# Async helpers are imported on first use: SQLAlchemy's asyncio layer needs the
# optional `greenlet` package (pip install corewishlib[database-async]), which
# purely synchronous services should not be forced to install.
_ASYNC_EXPORTS = (
    "AsyncRepositoryBase",
    "UnitOfWork",
    "async_session_scope",
    "create_async_session_factory",
    "dispose_async_engines",
    "get_async_engine",
)


def __getattr__(name):
    if name in _ASYNC_EXPORTS:
        from corewishlib.database import async_session

        return getattr(async_session, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "create_db_session",
    "create_session_factory",
    "dispose_engines",
    "get_engine",
    "session_scope",
    "AsyncRepositoryBase",
    "UnitOfWork",
    "async_session_scope",
    "create_async_session_factory",
    "dispose_async_engines",
    "get_async_engine",
    "MigrationConfig",
    "create_alembic_config",
    "create_migration",
    "downgrade_database",
    "upgrade_database",
    "SeederRegistry",
    "RepositoryBase",
    "Base",
    "BaseModel",
    "TimestampMixin",
    "SoftDeleteMixin",
    "RetryMixin",
    "StatusMixin",
]
