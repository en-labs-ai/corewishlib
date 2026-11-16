"""
Async SQLAlchemy 2.0 support: engine/session factory, a transactional scope,
a generic async repository and a Unit of Work.

Install an async driver alongside ``corewishlib[database]`` — e.g. ``asyncpg``
(PostgreSQL) or ``aiosqlite`` (SQLite) — and use its URL scheme:
``postgresql+asyncpg://...`` / ``sqlite+aiosqlite:///./app.db``.

Usage:
    SessionLocal = create_async_session_factory("postgresql+asyncpg://user:pass@host/db")

    # 1) Simple transactional scope
    async with async_session_scope(SessionLocal) as session:
        session.add(User(name="Ada"))

    # 2) Repository + Unit of Work (several repositories, one transaction —
    #    the EF Core DbContext.SaveChangesAsync() experience)
    class UserRepository(AsyncRepositoryBase[User]):
        model_class = User

    async with UnitOfWork(SessionLocal) as uow:
        users = uow.repository(UserRepository)
        await users.add(User(name="Ada"))
        await uow.commit()          # nothing is persisted without this
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, Generic, List, Optional, Sequence, Type, TypeVar

from loguru import logger
from sqlalchemy import func, select

try:
    from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
except ImportError as exc:  # greenlet missing
    raise ImportError(
        "Async database support needs SQLAlchemy's asyncio extra. "
        "Install with: pip install corewishlib[database-async]"
    ) from exc

from corewishlib.database.session import _is_sqlite_memory

T = TypeVar("T")
R = TypeVar("R", bound="AsyncRepositoryBase")

_async_engines: Dict[str, AsyncEngine] = {}


def get_async_engine(
    connection_string: str,
    pool_size: int = 5,
    max_overflow: int = 10,
    pool_pre_ping: bool = True,
    echo: bool = False,
    **kwargs: Any,
) -> AsyncEngine:
    """Get or create an ``AsyncEngine`` (cached by connection string)."""
    if connection_string not in _async_engines:
        if not _is_sqlite_memory(connection_string):
            kwargs.setdefault("pool_size", pool_size)
            kwargs.setdefault("max_overflow", max_overflow)
        _async_engines[connection_string] = create_async_engine(
            connection_string, pool_pre_ping=pool_pre_ping, echo=echo, **kwargs,
        )
        logger.debug("Async database engine created")
    return _async_engines[connection_string]


async def dispose_async_engines() -> None:
    """Close every cached async engine (call from the application shutdown hook)."""
    for engine in _async_engines.values():
        await engine.dispose()
    _async_engines.clear()


def create_async_session_factory(connection_string: str, **engine_kwargs: Any) -> async_sessionmaker:
    """Build an ``async_sessionmaker`` bound to the (cached) async engine.

    ``expire_on_commit=False`` is required in async code: expired attributes
    would otherwise trigger implicit (and illegal) lazy I/O after commit.
    """
    return async_sessionmaker(get_async_engine(connection_string, **engine_kwargs), expire_on_commit=False)


@asynccontextmanager
async def async_session_scope(session_factory: async_sessionmaker) -> AsyncIterator[AsyncSession]:
    """Commit when the block finishes, roll back when it raises, always close."""
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


class AsyncRepositoryBase(Generic[T]):
    """
    Generic async CRUD repository (SQLAlchemy 2.0 ``select()`` style).

    The repository never commits: it only ``flush()``es so generated keys are
    available. The caller (``UnitOfWork`` / ``async_session_scope``) owns the
    transaction, which lets several repositories share one atomic commit.

    Subclass and set ``model_class``, or pass the model to the constructor::

        class UserRepository(AsyncRepositoryBase[User]):
            model_class = User

            async def get_by_email(self, email: str) -> Optional[User]:
                return await self.first_by(email=email)
    """

    model_class: Type[T]

    def __init__(self, session: AsyncSession, model_class: Optional[Type[T]] = None) -> None:
        self.session = session
        if model_class is not None:
            self.model_class = model_class
        if getattr(self, "model_class", None) is None:
            raise TypeError(f"{type(self).__name__} needs a model_class (class attribute or constructor argument)")

    # -- Read --

    async def get_by_id(self, entity_id: Any) -> Optional[T]:
        return await self.session.get(self.model_class, entity_id)

    async def get_all(
        self, limit: Optional[int] = None, offset: int = 0, order_by: Optional[Any] = None,
    ) -> List[T]:
        stmt = select(self.model_class)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        if offset > 0:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list((await self.session.scalars(stmt)).all())

    async def filter_by(self, **filters: Any) -> List[T]:
        stmt = select(self.model_class).filter_by(**filters)
        return list((await self.session.scalars(stmt)).all())

    async def first_by(self, **filters: Any) -> Optional[T]:
        stmt = select(self.model_class).filter_by(**filters).limit(1)
        return (await self.session.scalars(stmt)).first()

    async def exists(self, **filters: Any) -> bool:
        return await self.first_by(**filters) is not None

    async def count(self, **filters: Any) -> int:
        stmt = select(func.count()).select_from(self.model_class).filter_by(**filters)
        return int(await self.session.scalar(stmt) or 0)

    # -- Write (flush only; the unit of work commits) --

    async def add(self, entity: T) -> T:
        self.session.add(entity)
        await self.session.flush()
        return entity

    async def add_many(self, entities: Sequence[T]) -> None:
        self.session.add_all(entities)
        await self.session.flush()

    async def update(self, entity_id: Any, **values: Any) -> Optional[T]:
        """Set the given attributes on the entity. Unknown attribute names raise."""
        entity = await self.get_by_id(entity_id)
        if entity is None:
            return None
        for key, value in values.items():
            if not hasattr(entity, key):
                raise AttributeError(f"{self.model_class.__name__} has no attribute '{key}'")
            setattr(entity, key, value)
        await self.session.flush()
        return entity

    async def delete(self, entity_id: Any) -> bool:
        entity = await self.get_by_id(entity_id)
        if entity is None:
            return False
        await self.session.delete(entity)
        await self.session.flush()
        return True


class UnitOfWork:
    """
    One transaction shared by any number of repositories.

    Changes are persisted only by an explicit ``await uow.commit()``; leaving
    the block without committing (or with an exception) rolls everything back.
    """

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self._session_factory = session_factory
        self.session: Optional[AsyncSession] = None

    async def __aenter__(self) -> "UnitOfWork":
        self.session = self._session_factory()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        try:
            await self.session.rollback()  # no-op after a successful commit
        finally:
            await self.session.close()
            self.session = None

    def repository(self, repository_class: Type[R], *args: Any, **kwargs: Any) -> R:
        """Create a repository bound to this unit of work's session."""
        return repository_class(self.session, *args, **kwargs)

    async def commit(self) -> None:
        await self.session.commit()

    async def rollback(self) -> None:
        await self.session.rollback()
