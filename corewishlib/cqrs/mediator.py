"""
CQRS primitives: Command, Query, and an async Mediator.

Commands change state, queries read it — each message type has exactly one
handler. ``Mediator.send()`` routes a message instance to its handler, so
callers (e.g. FastAPI routes) depend only on message shapes, never on
handler classes.

Usage:
    from dataclasses import dataclass
    from corewishlib.cqrs import Command, Mediator

    @dataclass
    class CreateOrder(Command):
        product_id: str

    class CreateOrderHandler:
        def __init__(self, repository):
            self._repository = repository

        async def handle(self, command: CreateOrder) -> str:
            return await self._repository.add(command.product_id)

    mediator = Mediator()
    mediator.register(CreateOrder, CreateOrderHandler(repo))
    order_id = await mediator.send(CreateOrder(product_id="p1"))
"""

from __future__ import annotations

from typing import Any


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
        self._handlers: dict[type, Any] = {}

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
    def registered_types(self) -> list[type]:
        """Message types currently registered (useful for startup assertions)."""
        return list(self._handlers.keys())
