"""
AutoMapper-style object-to-object mapping.

Declare a mapping once with ``create_map()`` (like AutoMapper's
``CreateMap<TSource, TDest>()``), then convert instances with ``map()``.
Field matching and any custom per-field transforms are resolved once, at
``create_map()`` time — ``map()`` itself is just attribute copying, with no
per-call reflection, so it stays cheap on hot paths (e.g. mapping a whole
list of entities for a GET endpoint).

Usage:
    from corewishlib.mapping import default_mapper

    default_mapper.create_map(Order, OrderDTO)  # same-named fields, auto-copied
    default_mapper.create_map(
        Order, OrderSummaryDTO,
        extra={"item_count": lambda order: len(order.items)},  # computed field
    )

    dto = default_mapper.map(order, OrderDTO)
    summaries = default_mapper.map_many(orders, OrderSummaryDTO)
"""

from __future__ import annotations

import dataclasses
from typing import Any, Callable, Dict, Optional, Tuple


def _field_names(cls: type) -> set:
    """Declared field names for a pydantic model, a dataclass, or a plain class."""
    model_fields = getattr(cls, "model_fields", None)  # pydantic v2 BaseModel
    if model_fields is not None:
        return set(model_fields.keys())
    if dataclasses.is_dataclass(cls):
        return {f.name for f in dataclasses.fields(cls)}
    # Plain class: annotations declared anywhere in the hierarchy.
    names: set = set()
    for klass in cls.__mro__:
        names.update(getattr(klass, "__annotations__", {}).keys())
    return names


class _MapProfile:
    """Precomputed mapping plan from one source type to one destination type."""

    __slots__ = ("dest_type", "direct_fields", "extra")

    def __init__(self, dest_type: type, direct_fields: Tuple[str, ...], extra: Dict[str, Callable[[Any], Any]]):
        self.dest_type = dest_type
        self.direct_fields = direct_fields
        self.extra = extra

    def build(self, source: Any) -> Any:
        values = {name: getattr(source, name) for name in self.direct_fields}
        for name, transform in self.extra.items():
            values[name] = transform(source)
        return self.dest_type(**values)


class Mapper:
    """
    A registry of source-type -> dest-type mapping profiles.

    Not thread-hostile: ``create_map()`` is meant to run at startup; ``map()``
    only reads the precomputed profile, so concurrent reads from request
    handlers are safe.
    """

    def __init__(self) -> None:
        self._profiles: Dict[Tuple[type, type], _MapProfile] = {}

    def create_map(self, source_type: type, dest_type: type, extra: Optional[dict] = None) -> "Mapper":
        """
        Declare a mapping from *source_type* to *dest_type*.

        Fields present on *dest_type* are copied from the same-named
        attribute on *source_type* automatically. Pass *extra* for computed
        or renamed fields: ``{dest_field_name: lambda source: value}`` —
        the AutoMapper ``.ForMember(d => d.X, opt => opt.MapFrom(...))``
        equivalent.

        Returns ``self`` so calls can be chained.
        """
        extra = extra or {}
        dest_fields = _field_names(dest_type)
        source_fields = _field_names(source_type)
        # Only fields the source actually declares are auto-copied; unknown
        # source shapes (no fields introspectable) fall back to "try it",
        # which raises a clear AttributeError from build() if truly missing.
        direct_fields = tuple(
            name for name in dest_fields
            if name not in extra and (not source_fields or name in source_fields)
        )
        self._profiles[(source_type, dest_type)] = _MapProfile(dest_type, direct_fields, dict(extra))
        return self

    def map(self, source: Any, dest_type: type) -> Any:
        """Convert *source* to *dest_type* using its registered profile.

        Raises:
            LookupError: when no ``create_map(type(source), dest_type)`` was declared.
        """
        profile = self._profiles.get((type(source), dest_type))
        if profile is None:
            # Fall back to a profile declared for a base class (e.g. a mapped
            # entity subclass), then remember it so the next lookup is direct.
            for base in type(source).__mro__[1:]:
                profile = self._profiles.get((base, dest_type))
                if profile is not None:
                    self._profiles[(type(source), dest_type)] = profile
                    break
        if profile is None:
            raise LookupError(
                f"No mapping from {type(source).__name__} to {dest_type.__name__}. "
                "Call create_map() once at startup before using map()."
            )
        return profile.build(source)

    def map_many(self, sources, dest_type: type) -> list:
        """Convenience: map an iterable of sources to a list of *dest_type*."""
        return [self.map(item, dest_type) for item in sources]


# Convenience singleton — mirrors corewishlib.events.default_bus. Most
# services need exactly one mapper; use Mapper() directly if you need
# isolated mapping configurations (e.g. per-tenant).
default_mapper = Mapper()
