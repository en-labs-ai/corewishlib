"""
Generic repository pattern for SQLAlchemy models.

Usage:
    class UserRepository(RepositoryBase):
        def __init__(self, session):
            super().__init__(session, User)
"""

from datetime import timedelta
from typing import Any, Generic, List, Optional, Type, TypeVar

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from loguru import logger

from corewishlib.utils import utc_now_naive

T = TypeVar("T")


class RepositoryBase(Generic[T]):
    """
    Generic CRUD repository for SQLAlchemy models.

    Provides get_by_id, get_all, filter_by, add, update, delete,
    pagination, and retry scheduling helpers.

    By default every write commits immediately. Pass ``auto_commit=False``
    to only flush, and commit yourself (``repo.commit()`` or
    ``session_scope``) — that lets several writes share one transaction.
    A failed commit/flush always rolls the session back, so the session
    stays usable for the next operation.

    For asyncio code use ``corewishlib.database.AsyncRepositoryBase``.
    """

    def __init__(self, session: Session, model_class: Type[T], auto_commit: bool = True):
        self.session = session
        self.model_class = model_class
        self.auto_commit = auto_commit

    def _save(self) -> None:
        """Commit (or flush when auto_commit is off); roll back on failure."""
        try:
            if self.auto_commit:
                self.session.commit()
            else:
                self.session.flush()
        except Exception:
            self.session.rollback()
            raise

    # -- Read --

    def get_by_id(self, entity_id: Any) -> Optional[T]:
        return self.session.get(self.model_class, entity_id)

    def get_all(
        self,
        limit: Optional[int] = None,
        offset: int = 0,
        order_by: Optional[Any] = None,
    ) -> List[T]:
        query = self.session.query(self.model_class)
        if order_by is not None:
            query = query.order_by(order_by)
        if offset > 0:
            query = query.offset(offset)
        if limit is not None:
            query = query.limit(limit)
        return query.all()

    def filter_by(self, **kwargs: Any) -> List[T]:
        return self.session.query(self.model_class).filter_by(**kwargs).all()

    def first_by(self, **kwargs: Any) -> Optional[T]:
        return self.session.query(self.model_class).filter_by(**kwargs).first()

    def exists(self, **kwargs: Any) -> bool:
        """Return True when at least one row matches the given filters."""
        return self.first_by(**kwargs) is not None

    def count(self, **kwargs: Any) -> int:
        if kwargs:
            return self.session.query(self.model_class).filter_by(**kwargs).count()
        return self.session.query(self.model_class).count()

    def paginate(
        self, page: int = 1, per_page: int = 20,
        order_by: Optional[Any] = None, **filters: Any,
    ) -> List[T]:
        if page < 1:
            raise ValueError("page must be greater than or equal to 1")
        if per_page < 1:
            raise ValueError("per_page must be greater than or equal to 1")
        query = self.session.query(self.model_class)
        if filters:
            query = query.filter_by(**filters)
        if order_by is not None:
            query = query.order_by(order_by)
        return query.offset((page - 1) * per_page).limit(per_page).all()

    # -- Write --

    def add(self, entity: T) -> Any:
        self.session.add(entity)
        self._save()
        return getattr(entity, "id", None)

    def add_many(self, entities: List[T]) -> None:
        self.session.add_all(entities)
        self._save()

    def update(self, entity_id: Any, **kwargs: Any) -> Optional[T]:
        entity = self.get_by_id(entity_id)
        if entity is None:
            logger.warning(f"{self.model_class.__name__} {entity_id} not found")
            return None
        for key, value in kwargs.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
        self._save()
        return entity

    def delete(self, entity_id: Any) -> bool:
        entity = self.get_by_id(entity_id)
        if entity is None:
            return False
        self.session.delete(entity)
        self._save()
        return True

    def commit(self) -> None:
        try:
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def rollback(self) -> None:
        self.session.rollback()

    def refresh(self, entity: T) -> None:
        self.session.refresh(entity)

    # -- Status / Retry helpers (for models with StatusMixin / RetryMixin) --

    def update_status(
        self, entity_id: Any, is_finished: bool,
        success: bool = True, error_message: Optional[str] = None,
        retry_delay_hours: int = 1,
    ) -> Optional[T]:
        entity = self.get_by_id(entity_id)
        if entity is None:
            return None

        entity.is_finished = is_finished
        entity.is_success = success
        entity.error_message = error_message

        if not success and not is_finished and hasattr(entity, "next_retry_at"):
            entity.last_retry_at = utc_now_naive()
            entity.next_retry_at = utc_now_naive() + timedelta(hours=retry_delay_hours)

        self._save()
        return entity

    def get_next_unprocessed(self, order_column: Optional[Any] = None) -> Optional[T]:
        now = utc_now_naive()
        query = self.session.query(self.model_class).filter(
            and_(
                self.model_class.is_finished.is_(False),
                or_(
                    self.model_class.next_retry_at.is_(None),
                    self.model_class.next_retry_at <= now,
                ),
            )
        )
        if order_column is not None:
            query = query.order_by(order_column)
        elif hasattr(self.model_class, "created_at"):
            query = query.order_by(self.model_class.created_at)
        return query.first()

    def get_failed_for_retry(self) -> List[T]:
        now = utc_now_naive()
        return (
            self.session.query(self.model_class)
            .filter(and_(
                self.model_class.is_finished.is_(False),
                self.model_class.is_success.is_(False),
                self.model_class.next_retry_at <= now,
            ))
            .order_by(self.model_class.created_at)
            .all()
        )

    def mark_processing(self, entity_id: Any, is_processing: bool) -> bool:
        entity = self.get_by_id(entity_id)
        if entity is None:
            return False
        entity.is_processing = is_processing
        self._save()
        return True
