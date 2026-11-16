"""
ValidationBehavior — the FluentValidation + MediatR combo: a pipeline
behavior that validates a command/query before its handler runs.

Usage:
    mediator.register_package("myapp.application", services={...})
    mediator.add_behavior(ValidationBehavior(mediator.validators))

``mediator.validators`` is populated automatically by ``register_package()``
from ``XxxCommandValidator``/``XxxQueryValidator`` classes it discovers, so
this line rarely needs to change as use cases are added.
"""

from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, Dict

from corewishlib.cqrs import PipelineBehavior
from corewishlib.exceptions import ValidationException


class ValidationBehavior(PipelineBehavior):
    """Runs the matching validator (if any) before continuing the pipeline.

    Raises ``corewishlib.exceptions.ValidationException`` (HTTP 422) for an
    invalid message — handlers never run against invalid input. The exception
    carries every failure as ``errors=[{"field": ..., "message": ...}]``, which
    ``ExceptionHandlerMiddleware`` includes in the response body.

    A validator's ``validate()`` may be sync or async (e.g. to check
    uniqueness against a repository).
    """

    def __init__(self, validators: Dict[type, Any]) -> None:
        # Stores the *reference* to the mediator's validators dict, so
        # entries added by register_package() after construction still apply.
        self._validators = validators

    async def handle(self, message: Any, next_handler: Callable[[], Awaitable[Any]]) -> Any:
        validator = self._validators.get(type(message))
        if validator is not None:
            result = validator.validate(message)
            if inspect.isawaitable(result):
                result = await result
            if not result.is_valid:
                to_errors = getattr(result, "to_errors", None)
                raise ValidationException(
                    result.error_message(),
                    errors=to_errors() if callable(to_errors) else None,
                )
        return await next_handler()
