"""
Paginator — applies pagination params to SQLAlchemy queries.
Separated from models so domain logic stays free of ORM dependencies.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional, TypeVar

from corewishlib.pagination.models import (
    CursorParams,
    CursorResult,
    PageParams,
    PageResult,
)

T = TypeVar("T")


class OffsetPaginator:
    """
    Applies offset pagination to a SQLAlchemy query.

    Example::

        paginator = OffsetPaginator()
        result = await paginator.paginate(
            query=db.query(User),
            params=PageParams(page=2, page_size=20),
            count_query=db.query(func.count(User.id)),
        )
    """

    async def paginate(
        self,
        query: Any,
        params: PageParams,
        count_query: Optional[Any] = None,
        transform: Optional[Callable] = None,
    ) -> PageResult:
        """
        Execute *query* with offset pagination.

        Args:
            query: SQLAlchemy query object.
            params: PageParams instance.
            count_query: Optional separate count query. Falls back to query.count().
            transform: Optional function applied to each item.
        """
        total = count_query.scalar() if count_query else query.count()
        rows = query.offset(params.offset).limit(params.limit).all()
        items = [transform(r) for r in rows] if transform else list(rows)
        return PageResult(items=items, total=total, page=params.page, page_size=params.page_size)


class CursorPaginator:
    """
    Applies cursor-based pagination to a SQLAlchemy query.
    Cursor must reference a monotonically increasing column (e.g. created_at, id).

    Example::

        paginator = CursorPaginator(cursor_column=User.id)
        result = await paginator.paginate(
            query=db.query(User).order_by(User.id),
            params=CursorParams(cursor=None, page_size=20),
        )
    """

    def __init__(self, cursor_column: Any) -> None:
        self._col = cursor_column

    async def paginate(
        self,
        query: Any,
        params: CursorParams,
        transform: Optional[Callable] = None,
    ) -> CursorResult:
        cursor_value = params.decode_cursor()
        if cursor_value is not None:
            query = query.filter(self._col > cursor_value)

        rows = query.limit(params.page_size + 1).all()
        has_next = len(rows) > params.page_size
        rows = rows[: params.page_size]

        items = [transform(r) for r in rows] if transform else list(rows)

        next_cursor = None
        if has_next and rows:
            last = rows[-1]
            raw_value = getattr(last, self._col.key, None)
            if raw_value is not None:
                next_cursor = CursorResult.encode_cursor(raw_value)

        return CursorResult(
            items=items,
            next_cursor=next_cursor,
            has_next=has_next,
            page_size=params.page_size,
        )


def paginate_list(items: List[T], params: PageParams) -> PageResult[T]:
    """Paginate an in-memory list without a database query."""
    total = len(items)
    sliced = items[params.offset: params.offset + params.limit]
    return PageResult(items=sliced, total=total, page=params.page, page_size=params.page_size)
