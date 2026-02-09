"""
Generic repository pattern for SQLAlchemy models.

Usage:
    class UserRepository(RepositoryBase):
        def __init__(self, session):
            super().__init__(session, User)
"""

from datetime import datetime, timedelta
from typing import Any, Generic, List, Optional, Type, TypeVar

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from loguru import logger

T = TypeVar("T")


class RepositoryBase(Generic[T]):
    """
    Generic CRUD repository for SQLAlchemy models.

    Provides get_by_id, get_all, filter_by, add, update, delete,
    pagination, and retry scheduling helpers.
    """

    def __init__(self, session: Session, model_class: Type[T]):
        self.session = session
        self.model_class = model_class

    # -- Read --

    def get_by_id(self, entity_id: Any) -> Optional[T]:
        return self.session.query(self.model_class).filter(
            self.model_class.id == entity_id
        ).first()

    def get_all(self) -> List[T]:
        return self.session.query(self.model_class).all()

    def filter_by(self, **kwargs: Any) -> List[T]:
        return self.session.query(self.model_class).filter_by(**kwargs).all()

    def first_by(self, **kwargs: Any) -> Optional[T]:
        return self.session.query(self.model_class).filter_by(**kwargs).first()

    def count(self, **kwargs: Any) -> int:
        if kwargs:
            return self.session.query(self.model_class).filter_by(**kwargs).count()
        return self.session.query(self.model_class).count()

    def paginate(
        self, page: int = 1, per_page: int = 20,
        order_by: Optional[Any] = None, **filters: Any,
    ) -> List[T]:
        query = self.session.query(self.model_class)
        if filters:
            query = query.filter_by(**filters)
        if order_by is not None:
            query = query.order_by(order_by)
        return query.offset((page - 1) * per_page).limit(per_page).all()

    # -- Write --

    def add(self, entity: T) -> Any:
        self.session.add(entity)
        self.session.commit()
        return getattr(entity, "id", None)

    def add_many(self, entities: List[T]) -> None:
        self.session.add_all(entities)
        self.session.commit()

    def update(self, entity_id: Any, **kwargs: Any) -> Optional[T]:
        entity = self.get_by_id(entity_id)
        if entity is None:
            logger.warning(f"{self.model_class.__name__} {entity_id} not found")
            return None
        for key, value in kwargs.items():
            if hasattr(entity, key):
                setattr(entity, key, value)
        self.session.commit()
        return entity

    def delete(self, entity_id: Any) -> bool:
        entity = self.get_by_id(entity_id)
        if entity is None:
            return False
        self.session.delete(entity)
        self.session.commit()
        return True

    def commit(self) -> None:
        self.session.commit()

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
            entity.last_retry_at = datetime.utcnow()
            entity.next_retry_at = datetime.utcnow() + timedelta(hours=retry_delay_hours)

        self.session.commit()
        return entity

    def get_next_unprocessed(self, order_column: Optional[Any] = None) -> Optional[T]:
        now = datetime.utcnow()
        query = self.session.query(self.model_class).filter(
            and_(
                self.model_class.is_finished == False,
                or_(
                    self.model_class.next_retry_at == None,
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
        now = datetime.utcnow()
        return (
            self.session.query(self.model_class)
            .filter(and_(
                self.model_class.is_finished == False,
                self.model_class.is_success == False,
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
        self.session.commit()
        return True
