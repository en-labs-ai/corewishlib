"""
SQLAlchemy session and engine management (synchronous).

Usage:
    # Recommended: one factory per application, one short-lived session per unit of work.
    SessionLocal = create_session_factory("postgresql+psycopg2://user:pass@host/db")

    with session_scope(SessionLocal) as session:      # commit on success, rollback on error
        session.add(User(name="Ada"))

    # Lower level:
    engine = get_engine("postgresql+psycopg2://user:pass@host/db")
    session = create_db_session("postgresql+psycopg2://user:pass@host/db")   # caller must close it

For asyncio applications see ``corewishlib.database.async_session``.
"""

from contextlib import contextmanager
from typing import Any, Dict, Iterator, Optional

from loguru import logger
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

_engines: Dict[str, Engine] = {}


def _is_sqlite_memory(connection_string: str) -> bool:
    """In-memory SQLite uses a single-connection pool that rejects sizing options."""
    return connection_string.startswith("sqlite") and (
        ":memory:" in connection_string or connection_string.rstrip("/").endswith("sqlite:")
        or connection_string in ("sqlite://", "sqlite+aiosqlite://")
    )


def get_engine(
    connection_string: str,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_pre_ping: bool = True,
    echo: bool = False,
    **kwargs: Any,
) -> Engine:
    """
    Get or create a SQLAlchemy engine (cached by connection string).

    Args:
        connection_string: Database URL.
        pool_size: Connection pool size.
        max_overflow: Max connections above pool_size.
        pool_pre_ping: Test connections before checkout.
        echo: Log all SQL statements.
    """
    if connection_string not in _engines:
        if not _is_sqlite_memory(connection_string):
            kwargs.setdefault("pool_size", pool_size)
            kwargs.setdefault("max_overflow", max_overflow)
        _engines[connection_string] = create_engine(
            connection_string,
            pool_pre_ping=pool_pre_ping,
            echo=echo,
            **kwargs,
        )
        logger.debug("Database engine created")

    return _engines[connection_string]


def dispose_engines() -> None:
    """Close every cached engine's connection pool (call on application shutdown)."""
    for engine in _engines.values():
        engine.dispose()
    _engines.clear()


def create_session_factory(connection_string: str, **engine_kwargs: Any) -> sessionmaker:
    """
    Build a ``sessionmaker`` bound to the (cached) engine for *connection_string*.

    ``expire_on_commit=False`` keeps loaded attributes readable after commit,
    which is what request handlers returning DTOs expect.
    """
    return sessionmaker(bind=get_engine(connection_string, **engine_kwargs), expire_on_commit=False)


@contextmanager
def session_scope(session_factory: sessionmaker) -> Iterator[Session]:
    """
    Transactional scope around a series of operations.

    Commits when the block finishes, rolls back when it raises, and always
    closes the session (returning its connection to the pool).
    """
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_db_session(
    connection_string: str,
    base: Optional[Any] = None,
    auto_create_tables: bool = True,
    **engine_kwargs: Any,
) -> Session:
    """
    Create a SQLAlchemy session. The caller owns it and must ``close()`` it;
    prefer ``create_session_factory()`` + ``session_scope()`` in services.

    Args:
        connection_string: Database URL.
        base: Declarative Base whose tables should be auto-created.
        auto_create_tables: Run ``Base.metadata.create_all()`` if a base is given.
    """
    engine = get_engine(connection_string, **engine_kwargs)

    if base is not None and auto_create_tables:
        base.metadata.create_all(engine)
        logger.debug("Database tables verified / created")

    session_factory = sessionmaker(bind=engine)
    session = session_factory()

    logger.success("Database session started successfully")
    return session
