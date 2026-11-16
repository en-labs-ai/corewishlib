"""
CQRS primitives: Command, Query, and an async Mediator with handler auto-discovery.

Commands change state, queries read it — each message type has exactly one
handler. ``Mediator.send()`` routes a message instance to its handler, so
callers (e.g. FastAPI routes) depend only on message shapes, never on
handler classes.

Handlers can be registered one by one with ``register()``, or discovered
automatically with ``register_package()`` — the equivalent of .NET's
``services.AddMediatR(assembly)``:

    mediator = Mediator()
    mediator.register_package(
        "myapp.application",
        services={
            OrderRepository: order_repository,   # injected by type annotation
            IEmailSender: email_sender,
        },
    )
    order_id = await mediator.send(CreateOrderCommand(product_id="p1"))

Discovery convention: each module under the package defines one use case —
a ``Command``/``Query`` subclass plus its handler class. Pairing is by name
(``CreateOrderCommand``/``GetOrderQuery`` -> ``CreateOrderHandler``/
``GetOrderHandler``), falling back to "the single message and single handler
in the module". Handler constructor parameters are resolved from *services*
by their type annotations, like a DI container.

Cross-cutting concerns (logging, validation, ...) attach as *pipeline
behaviors* — the same idea as MediatR's ``IPipelineBehavior<TRequest,
TResponse>`` — added once and applied to every ``send()`` call::

    mediator.add_behavior(LoggingBehavior())
    mediator.add_behavior(ValidationBehavior(mediator.validators))
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
import time
from abc import ABC, abstractmethod
from typing import Any, Awaitable, Callable, Optional, get_type_hints

from loguru import logger

_MISSING = object()

_MESSAGE_SUFFIXES = ("Command", "Query")
_VALIDATOR_SUFFIX = "Validator"


class Command:
    """Marker base class for state-changing messages (the write side)."""

    __slots__ = ()


class Query:
    """Marker base class for read-only messages (the read side)."""

    __slots__ = ()


class PipelineBehavior(ABC):
    """
    Cross-cutting logic wrapped around every ``mediator.send()`` call —
    the same role as MediatR's ``IPipelineBehavior<TRequest, TResponse>``.

    Register with ``mediator.add_behavior(...)``. The first behavior added
    is outermost (runs first, sees the final result last); ``next_handler``
    continues the pipeline — call it to reach the next behavior, or the
    handler once all behaviors have run.
    """

    @abstractmethod
    async def handle(self, message: Any, next_handler: Callable[[], Awaitable[Any]]) -> Any:
        """Do work, then ``return await next_handler()`` to continue the pipeline."""


class LoggingBehavior(PipelineBehavior):
    """Generic pipeline behavior: logs every dispatched message with timing.

    A minimal, reusable example of the mechanism — add domain-specific
    behaviors (auditing, metrics, transactions, ...) the same way.
    """

    async def handle(self, message: Any, next_handler: Callable[[], Awaitable[Any]]) -> Any:
        name = type(message).__name__
        started = time.perf_counter()
        try:
            result = await next_handler()
            logger.debug(f"CQRS {name} handled in {(time.perf_counter() - started) * 1000:.1f}ms")
            return result
        except Exception:
            logger.exception(f"CQRS {name} failed after {(time.perf_counter() - started) * 1000:.1f}ms")
            raise


class _PipelineRunner:
    """
    Walks the behavior chain for one ``send()`` call.

    One small object per call (instead of one nested closure per behavior)
    keeps the allocation cost constant regardless of how many behaviors are
    registered — cheap even on hot request paths.
    """

    __slots__ = ("_message", "_handle", "_behaviors", "_index")

    def __init__(self, message: Any, handle: Callable[[Any], Awaitable[Any]], behaviors: list) -> None:
        self._message = message
        self._handle = handle
        self._behaviors = behaviors
        self._index = 0

    async def __call__(self) -> Any:
        if self._index >= len(self._behaviors):
            return await self._handle(self._message)
        behavior = self._behaviors[self._index]
        self._index += 1
        return await behavior.handle(self._message, self)


class Mediator:
    """
    Routes command/query instances to their registered handler.

    A handler is either an object exposing an async ``handle(message)``
    method, or an async callable taking the message directly.
    """

    def __init__(self) -> None:
        self._handlers: dict = {}
        self._behaviors: list = []
        self.validators: dict = {}

    def register(self, message_type: type, handler: Any) -> None:
        """
        Register the single handler for a message type.

        Raises:
            ValueError: when the message type already has a handler
                (CQRS allows exactly one handler per command/query).
        """
        if message_type in self._handlers:
            raise ValueError(f"A handler is already registered for {message_type.__name__}")
        self._handlers[message_type] = handler

    def register_package(self, package_name: str, services: Optional[dict] = None) -> list:
        """
        Auto-discover and register every command/query handler in a package.

        Recursively imports all modules under *package_name*. In each module,
        ``Command``/``Query`` subclasses are paired with their handler class:
        first by naming convention (``XxxCommand``/``XxxQuery`` -> ``XxxHandler``),
        otherwise by "single message + single handler in the module". Handler
        ``__init__`` parameters are resolved from *services* by type annotation.

        A ``XxxCommandValidator``/``XxxQueryValidator`` class (any object
        exposing ``.validate(message)``, e.g. a ``corewishlib.validation.Validator``)
        is discovered the same way and collected into ``self.validators`` — read
        by ``ValidationBehavior``. It's looked for in the same module first, then,
        if not found there, in a sibling ``<module>_validator.py`` file next to it
        (e.g. ``delete_document.py`` -> ``delete_document_validator.py``) — so a
        command/query + handler can stay in one file while the validator lives in
        its own, if that split is preferred.

        Args:
            package_name: Dotted package to scan (e.g. ``"myapp.application"``).
            services: ``{type: instance}`` map used to resolve handler
                (and validator) constructor dependencies. Parameters with
                defaults may be omitted from the map.

        Returns:
            The list of message types that were registered.

        Raises:
            LookupError: when a message has no matching handler, or a handler
                dependency cannot be resolved from *services*.
        """
        services = services or {}
        registered: list = []

        for module in _iter_modules(package_name):
            classes = [
                obj for _, obj in inspect.getmembers(module, inspect.isclass)
                if obj.__module__ == module.__name__
            ]
            messages = [
                cls for cls in classes
                if issubclass(cls, (Command, Query)) and cls not in (Command, Query)
            ]
            if not messages:
                continue
            handler_classes = [
                cls for cls in classes
                if cls not in messages and callable(getattr(cls, "handle", None)) and not inspect.isabstract(cls)
            ]
            for message_type in messages:
                handler_cls = _find_handler(message_type, messages, handler_classes)
                if handler_cls is None:
                    raise LookupError(
                        f"No handler found for {message_type.__name__} in {module.__name__}. "
                        f"Define a class named {_expected_handler_name(message_type)} with an async handle() "
                        "method in the same module."
                    )
                self.register(message_type, _instantiate(handler_cls, services))
                registered.append(message_type)
                logger.debug(f"CQRS: {message_type.__name__} -> {handler_cls.__name__}")

                validator_cls = _find_validator(message_type, classes, module)
                if validator_cls is not None:
                    self.validators[message_type] = _instantiate(validator_cls, services)
                    logger.debug(f"CQRS: {message_type.__name__} validated by {validator_cls.__name__}")

        logger.info(f"CQRS: registered {len(registered)} handler(s) from {package_name}")
        return registered

    def add_behavior(self, behavior: PipelineBehavior) -> None:
        """
        Add a pipeline behavior that wraps every ``send()`` call.

        Order matters: the first behavior added is outermost. A typical order
        is logging first, then validation, so validation failures are still
        logged: ``add_behavior(LoggingBehavior())`` then
        ``add_behavior(ValidationBehavior(mediator.validators))``.
        """
        self._behaviors.append(behavior)

    async def send(self, message: Any) -> Any:
        """
        Dispatch a message through the pipeline (if any) to its handler.

        Raises:
            LookupError: when no handler is registered for the message type.
        """
        handler = self._handlers.get(type(message))
        if handler is None:
            raise LookupError(f"No handler registered for {type(message).__name__}")
        handle = getattr(handler, "handle", handler)
        if not self._behaviors:
            return await handle(message)  # fast path: no behaviors, no extra allocation
        return await _PipelineRunner(message, handle, self._behaviors)()

    @property
    def registered_types(self) -> list:
        """Message types currently registered (useful for startup assertions)."""
        return list(self._handlers.keys())


# ---------------------------------------------------------------------------
# Discovery helpers
# ---------------------------------------------------------------------------

def _iter_modules(package_name: str):
    """Yield the package's modules (recursively). Import errors propagate loudly."""
    package = importlib.import_module(package_name)
    yield package
    if not hasattr(package, "__path__"):
        return
    for _, module_name, _ in pkgutil.walk_packages(package.__path__, prefix=package.__name__ + "."):
        yield importlib.import_module(module_name)


def _expected_handler_name(message_type: type) -> str:
    """CreateOrderCommand -> CreateOrderHandler, GetOrderQuery -> GetOrderHandler."""
    name = message_type.__name__
    for suffix in _MESSAGE_SUFFIXES:
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    return f"{name}Handler"


def _find_handler(message_type: type, messages: list, handler_classes: list):
    """Pair a message with its handler: naming convention first, single-pair fallback."""
    expected = _expected_handler_name(message_type)
    for cls in handler_classes:
        if cls.__name__ == expected:
            return cls
    if len(messages) == 1 and len(handler_classes) == 1:
        return handler_classes[0]
    return None


def _find_validator(message_type: type, classes: list, module: Any):
    """Find `XxxCommandValidator`/`XxxQueryValidator`: same module first, then a
    sibling `<module>_validator.py` file next to it (duck-typed: needs .validate())."""
    expected = f"{message_type.__name__}{_VALIDATOR_SUFFIX}"
    for cls in classes:
        if cls.__name__ == expected and callable(getattr(cls, "validate", None)) and not inspect.isabstract(cls):
            return cls

    sibling_name = f"{module.__name__}_validator"
    try:
        sibling = importlib.import_module(sibling_name)
    except ModuleNotFoundError as exc:
        if exc.name != sibling_name:
            raise  # the validator file exists but one of ITS imports is broken
        return None
    for _, cls in inspect.getmembers(sibling, inspect.isclass):
        if (
            cls.__module__ == sibling.__name__
            and cls.__name__ == expected
            and callable(getattr(cls, "validate", None))
            and not inspect.isabstract(cls)
        ):
            return cls
    return None


def _instantiate(handler_cls: type, services: dict) -> Any:
    """Build the handler, resolving __init__ parameters from *services* by type."""
    try:
        hints = get_type_hints(handler_cls.__init__)
    except Exception:
        hints = getattr(handler_cls.__init__, "__annotations__", {})

    signature = inspect.signature(handler_cls.__init__)
    kwargs = {}
    for name, param in signature.parameters.items():
        if name == "self" or param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
            continue
        annotation = hints.get(name, param.annotation)
        resolved = _resolve(annotation, services)
        if resolved is not _MISSING:
            kwargs[name] = resolved
        elif param.default is not param.empty:
            continue  # optional dependency: keep the default
        else:
            raise LookupError(
                f"Cannot resolve parameter '{name}' of {handler_cls.__name__} "
                f"(annotation: {annotation!r}). Add its type to the services map "
                "passed to Mediator.register_package()."
            )
    return handler_cls(**kwargs)


def _resolve(annotation: Any, services: dict) -> Any:
    """Find a service for the annotation: exact key, subclass key, then instance check."""
    try:
        if annotation in services:
            return services[annotation]
    except TypeError:
        return _MISSING  # unhashable annotation

    if isinstance(annotation, type):
        for key, instance in services.items():
            if isinstance(key, type) and issubclass(key, annotation):
                return instance
        for instance in services.values():
            if isinstance(instance, annotation):
                return instance
    return _MISSING
