"""
SQLAlchemy base model with common mixins (timestamps, soft-delete, UUID PK).

Usage:
    from corewishlib.database import BaseModel, TimestampMixin, SoftDeleteMixin

    class User(BaseModel, TimestampMixin, SoftDeleteMixin):
        __tablename__ = "users"
        name = Column(String, nullable=False)
"""

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base

try:
    from uuid6 import uuid7 as default_uuid
except ImportError:
    from uuid import uuid4 as default_uuid

Base = declarative_base()


class BaseModel(Base):
    """Abstract base model with UUID primary key."""

    __abstract__ = True

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=default_uuid,
        nullable=False,
    )

    def to_dict(self) -> dict:
        """Convert model instance to dictionary."""
        return {col.name: getattr(self, col.name) for col in self.__table__.columns}

    def __repr__(self) -> str:
        pk = getattr(self, "id", None)
        return f"<{type(self).__name__}(id={pk})>"


class TimestampMixin:
    """Mixin that adds ``created_at`` and ``updated_at`` columns."""

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=True)


class SoftDeleteMixin:
    """Mixin for soft-delete support."""

    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)

    def soft_delete(self) -> None:
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()

    def restore(self) -> None:
        self.is_deleted = False
        self.deleted_at = None


class RetryMixin:
    """Mixin for entities that support retry scheduling."""

    is_processing = Column(Boolean, default=False, nullable=False)
    last_retry_at = Column(DateTime, nullable=True)
    next_retry_at = Column(DateTime, nullable=True)


class StatusMixin:
    """Mixin for entities that track processing status."""

    is_finished = Column(Boolean, default=False, nullable=False)
    is_success = Column(Boolean, nullable=True)
    error_message = Column(String, nullable=True)
