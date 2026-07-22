"""
FluentValidation-style validation: fluent rule declarations plus a small
result type. Mirrors .NET's ``AbstractValidator<T>`` / ``RuleFor(...)``.

Usage:
    from corewishlib.validation import Validator


    class CreateOrderCommandValidator(Validator):
        def __init__(self):
            super().__init__()
            self.rule_for("product_id", lambda c: c.product_id).not_empty()
            self.rule_for("quantity", lambda c: c.quantity).greater_than(0)

    result = CreateOrderCommandValidator().validate(command)
    if not result.is_valid:
        for failure in result.failures:
            print(failure.field, failure.message)

Rules are declared once (typically in ``__init__``) and ``validate()`` only
reads that fixed rule list — no per-call reflection, so a single validator
instance can safely be reused across many requests.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Generic, Optional, TypeVar

T = TypeVar("T")

# Simple, fast, good-enough-for-format-checks email pattern (not RFC-exhaustive;
# use pydantic's EmailStr at the DTO/wire boundary for stricter validation).
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True, slots=True)
class ValidationFailure:
    """One failed rule: which field, and why."""

    field: str
    message: str


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Outcome of running a Validator against one instance."""

    failures: tuple = ()

    @property
    def is_valid(self) -> bool:
        return not self.failures

    def error_message(self) -> str:
        """Join all failures into one human-readable string."""
        return "; ".join(f"{f.field}: {f.message}" for f in self.failures)


class RuleBuilder:
    """
    Fluent chain of checks for a single field, returned by ``Validator.rule_for()``.

    Each method appends a check function to the field's rule list and
    returns ``self``, so calls chain: ``.not_empty().max_length(120)``.
    """

    __slots__ = ("_validator", "_field", "_getter")

    def __init__(self, validator: "Validator", field_name: str, getter: Callable[[Any], Any]) -> None:
        self._validator = validator
        self._field = field_name
        self._getter = getter

    def _add(self, check: Callable[[Any], Optional[str]]) -> "RuleBuilder":
        self._validator._rules.append((self._field, self._getter, check))
        return self

    def not_none(self, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            return None if value is not None else (message or f"{self._field} is required")
        return self._add(check)

    def not_empty(self, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is None:
                return message or f"{self._field} must not be empty"
            if isinstance(value, str) and not value.strip():
                return message or f"{self._field} must not be empty"
            if hasattr(value, "__len__") and len(value) == 0:
                return message or f"{self._field} must not be empty"
            return None
        return self._add(check)

    def min_length(self, length: int, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is not None and len(value) < length:
                return message or f"{self._field} must be at least {length} characters"
            return None
        return self._add(check)

    def max_length(self, length: int, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is not None and len(value) > length:
                return message or f"{self._field} must be at most {length} characters"
            return None
        return self._add(check)

    def matches(self, pattern: str, message: Optional[str] = None) -> "RuleBuilder":
        compiled = re.compile(pattern)

        def check(value):
            if value is not None and not compiled.match(value):
                return message or f"{self._field} has an invalid format"
            return None
        return self._add(check)

    def email(self, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is not None and not _EMAIL_PATTERN.match(value):
                return message or f"{self._field} must be a valid email address"
            return None
        return self._add(check)

    def greater_than(self, minimum, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is not None and not value > minimum:
                return message or f"{self._field} must be greater than {minimum}"
            return None
        return self._add(check)

    def less_than(self, maximum, message: Optional[str] = None) -> "RuleBuilder":
        def check(value):
            if value is not None and not value < maximum:
                return message or f"{self._field} must be less than {maximum}"
            return None
        return self._add(check)

    def must(self, predicate: Callable[[Any], bool], message: str) -> "RuleBuilder":
        """Custom rule: fails when ``predicate(value)`` is falsy."""
        def check(value):
            return None if predicate(value) else message
        return self._add(check)


class Validator(Generic[T]):
    """
    Base class for a fluent validator over messages of type ``T``.

    Subclasses declare rules in ``__init__`` via ``self.rule_for(...)``.
    ``validate()`` just replays the precomputed rule list — cheap enough to
    call on every request.
    """

    def __init__(self) -> None:
        self._rules: list = []

    def rule_for(self, field_name: str, getter: Callable[[T], Any]) -> RuleBuilder:
        """Start a fluent rule chain for one field of the validated message."""
        return RuleBuilder(self, field_name, getter)

    def validate(self, instance: T) -> ValidationResult:
        """Run every declared rule against *instance* and collect failures."""
        failures = []
        for field_name, getter, check in self._rules:
            message = check(getter(instance))
            if message:
                failures.append(ValidationFailure(field_name, message))
        return ValidationResult(tuple(failures))
