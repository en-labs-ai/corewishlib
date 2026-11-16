"""
Paginator — applies pagination params to SQLAlchemy queries.
Separated from models so domain logic stays free of ORM dependencies.

Two flavours:

- ``OffsetPaginator`` / ``CursorPaginator`` work on legacy ``session.query(...)``
  objects (sync session).
- ``paginate_select()`` works on SQLAlchemy 2.0 ``select()`` statements with
  either a sync ``Session`` or an ``AsyncSession``.
"""

from __future__ import annotations

import inspect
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
            query=db.query(User).order_by(User.id),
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
            query: SQLAlchemy query object. Give it an ``order_by`` — without a
                stable order, rows can repeat or go missing between pages.
            params: PageParams instance.
            count_query: Optional separate count query. Falls back to query.count().
            transform: Optional function applied to each item.
        """
        total = count_query.scalar() if count_query is not None else query.count()
        rows = query.offset(params.offset).limit(params.limit).all()
        items = [transform(r) for r in rows] if transform else list(rows)
        return PageResult(items=items, total=total, page=params.page, page_size=params.page_size)


class CursorPaginator:
    """
    Applies cursor-based pagination to a SQLAlchemy query.
    Cursor must reference a unique, monotonically increasing column (e.g. id),
    and the query must be ordered by that column.

    Example::

        paginator = CursorPaginator(cursor_column=User.id)
        result = await paginator.paginate(
            query=db.query(User).order_by(User.id),
            params=CursorParams(cursor=None, page_size=20),
        )
    """

    def __init__(self, cursor_column: Any) -> None:
        self._col = cursor_column

    def _coerce(self, raw: str) -> Any:
        """Convert the decoded cursor text back to the column's Python type.

        Strict databases (PostgreSQL) reject ``integer_column > 'text'``, so the
        value must be compared with its real type.
        """
        try:
            python_type = self._col.type.python_type
        except (AttributeError, NotImplementedError):
            return raw
        if python_type is str:
            return raw
        try:
            if hasattr(python_type, "fromisoformat"):  # date / datetime / time
                return python_type.fromisoformat(raw)
            return python_type(raw)  # int, float, Decimal, UUID, ...
        except (TypeError, ValueError):
            return raw

    async def paginate(
        self,
        query: Any,
        params: CursorParams,
        transform: Optional[Callable] = None,
    ) -> CursorResult:
        cursor_value = params.decode_cursor()
        if cursor_value is not None:
            query = query.filter(self._col > self._coerce(cursor_value))

        rows = query.limit(params.page_size + 1).all()
        has_next = len(rows) > params.page_size
        rows = rows[: params.page_size]

        items = [transform(r) for r in rows] if transform else list(rows)

        next_cursor = None
        if has_next and rows:
            last = rows[-1]
            raw_value = getattr(last, self._col.key, None)
            if raw_value is not None:
                next_cursor = CursorResult.encode_cursor(
                    raw_value.isoformat() if hasattr(raw_value, "isoformat") else raw_value
                )

        return CursorResult(
            items=items,
            next_cursor=next_cursor,
            has_next=has_next,
            page_size=params.page_size,
        )


async def paginate_select(
    session: Any,
    statement: Any,
    params: PageParams,
    transform: Optional[Callable] = None,
    scalars: bool = True,
) -> PageResult:
    """
    Offset-paginate a SQLAlchemy 2.0 ``select()`` with a ``Session`` or ``AsyncSession``.

    The total is computed with ``SELECT count(*) FROM (<statement without ORDER BY>)``.

    Args:
        session: ``Session`` or ``AsyncSession``.
        statement: ``select(...)`` — include an ``order_by`` for stable pages.
        params: PageParams instance.
        transform: Optional function applied to each row/entity.
        scalars: Return ORM entities (first column of each row). Set False for
            multi-column selects to get ``Row`` objects.

    Example::

        result = await paginate_select(
            session, select(User).where(User.is_active).order_by(User.id), PageParams(page=1),
            transform=UserDTO.model_validate,
        )
    """
    from sqlalchemy import func, select

    count_stmt = select(func.count()).select_from(statement.order_by(None).subquery())
    page_stmt = statement.offset(params.offset).limit(params.limit)

    total = await _maybe_await(session.scalar(count_stmt))
    result = await _maybe_await(session.execute(page_stmt))
    rows = result.scalars().all() if scalars else result.all()

    items = [transform(r) for r in rows] if transform else list(rows)
    return PageResult(items=items, total=int(total or 0), page=params.page, page_size=params.page_size)


async def _maybe_await(value: Any) -> Any:
    """Await AsyncSession results; pass sync Session results straight through."""
    return await value if inspect.isawaitable(value) else value


def paginate_list(items: List[T], params: PageParams) -> PageResult[T]:
    """Paginate an in-memory list without a database query."""
    total = len(items)
    sliced = items[params.offset: params.offset + params.limit]
    return PageResult(items=sliced, total=total, page=params.page, page_size=params.page_size)
