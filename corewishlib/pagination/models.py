"""
Pagination data models — pure value objects, no framework dependencies.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any, Generic, List, Optional, TypeVar

T = TypeVar("T")


@dataclass
class PageParams:
    """Input params for offset-based pagination."""

    page: int = 1
    page_size: int = 20

    def __post_init__(self) -> None:
        if self.page < 1:
            raise ValueError("page must be >= 1")
        if not (1 <= self.page_size <= 1000):
            raise ValueError("page_size must be between 1 and 1000")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


@dataclass
class CursorParams:
    """Input params for cursor-based pagination (stable under inserts)."""

    cursor: Optional[str] = None
    page_size: int = 20

    def __post_init__(self) -> None:
        if not (1 <= self.page_size <= 1000):
            raise ValueError("page_size must be between 1 and 1000")

    def decode_cursor(self) -> Optional[str]:
        if not self.cursor:
            return None
        try:
            return base64.urlsafe_b64decode(self.cursor.encode()).decode()
        except Exception:
            return None


@dataclass
class PageResult(Generic[T]):
    """Output of offset-based pagination."""

    items: List[T]
    total: int
    page: int
    page_size: int

    @property
    def total_pages(self) -> int:
        return max(1, -(-self.total // self.page_size))  # ceiling division

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages

    @property
    def has_prev(self) -> bool:
        return self.page > 1

    def to_dict(self) -> dict:
        return {
            "items": self.items,
            "total": self.total,
            "page": self.page,
            "page_size": self.page_size,
            "total_pages": self.total_pages,
            "has_next": self.has_next,
            "has_prev": self.has_prev,
        }


@dataclass
class CursorResult(Generic[T]):
    """Output of cursor-based pagination."""

    items: List[T]
    next_cursor: Optional[str]
    has_next: bool
    page_size: int

    @staticmethod
    def encode_cursor(value: Any) -> str:
        return base64.urlsafe_b64encode(str(value).encode()).decode()

    def to_dict(self) -> dict:
        return {
            "items": self.items,
            "next_cursor": self.next_cursor,
            "has_next": self.has_next,
            "page_size": self.page_size,
        }
