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
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from typing import Any, Optional, get_type_hints

from loguru import logger

_MISSING = object()

_MESSAGE_SUFFIXES = ("Command", "Query")


class Command:
    """Marker base class for state-changing messages (the write side)."""

    __slots__ = ()


class Query:
    """Marker base class for read-only messages (the read side)."""

    __slots__ = ()


class Mediator:
    """
    Routes command/query instances to their registered handler.

    A handler is either an object exposing an async ``handle(message)``
    method, or an async callable taking the message directly.
    """

    def __init__(self) -> None:
        self._handlers: dict = {}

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

        Args:
            package_name: Dotted package to scan (e.g. ``"myapp.application"``).
            services: ``{type: instance}`` map used to resolve handler
                constructor dependencies. Parameters with defaults may be
                omitted from the map.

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

        logger.info(f"CQRS: registered {len(registered)} handler(s) from {package_name}")
        return registered

    async def send(self, message: Any) -> Any:
        """
        Dispatch a message to its handler and return the handler's result.

        Raises:
            LookupError: when no handler is registered for the message type.
        """
        handler = self._handlers.get(type(message))
        if handler is None:
            raise LookupError(f"No handler registered for {type(message).__name__}")
        handle = getattr(handler, "handle", handler)
        return await handle(message)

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
