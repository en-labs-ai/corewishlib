"""
SQLAlchemy session and engine management.

Usage:
    session = create_db_session("postgresql+psycopg2://user:pass@host/db")
    engine = get_engine("postgresql+psycopg2://user:pass@host/db")
"""

from typing import Any, Dict, Optional

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from loguru import logger


_engines: Dict[str, Engine] = {}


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
        _engines[connection_string] = create_engine(
            connection_string,
            pool_size=pool_size,
            max_overflow=max_overflow,
            pool_pre_ping=pool_pre_ping,
            echo=echo,
            **kwargs,
        )
        logger.debug("Database engine created")

    return _engines[connection_string]


def create_db_session(
    connection_string: str,
    base: Optional[Any] = None,
    auto_create_tables: bool = True,
    **engine_kwargs: Any,
) -> Session:
    """
    Create a SQLAlchemy session.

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
