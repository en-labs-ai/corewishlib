"""
EventBus — the in-process pub/sub broker for domain events.

Design decisions:
  - Handlers registered per event type (type-safe dispatch).
  - Async-first: all handlers must be coroutines.
  - Error isolation: one failing handler never blocks others.
  - Ordered: handlers run sequentially within a single publish call
    to keep side effects predictable.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Awaitable, Callable, DefaultDict, List, Type

from loguru import logger

from corewishlib.events.event import DomainEvent

EventHandler = Callable[[DomainEvent], Awaitable[None]]


class EventBus:
    """
    Lightweight async domain event bus.

    Example::

        bus = EventBus()

        @bus.subscribe(UserCreated)
        async def send_welcome_email(event: UserCreated) -> None:
            await mailer.send(event.email, "Welcome!")

        await bus.publish(UserCreated(user_id="1", email="john@example.com"))
    """

    def __init__(self) -> None:
        self._handlers: DefaultDict[Type[DomainEvent], List[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: Type[DomainEvent]) -> Callable:
        """Decorator that registers a handler for *event_type*."""
        def decorator(handler: EventHandler) -> EventHandler:
            self._handlers[event_type].append(handler)
            logger.debug(f"EventBus: subscribed '{handler.__qualname__}' to '{event_type.__name__}'")
            return handler
        return decorator

    def register(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """Programmatically register a handler (useful in DI containers)."""
        self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        self._handlers[event_type] = [h for h in self._handlers[event_type] if h is not handler]

    async def publish(self, event: DomainEvent) -> None:
        """
        Dispatch *event* to all registered handlers sequentially.
        Errors in individual handlers are logged but do not propagate.
        """
        handlers = self._handlers.get(type(event), [])
        if not handlers:
            logger.debug(f"EventBus: no handlers for '{event.event_name}' — skipping")
            return

        logger.debug(f"EventBus: publishing '{event.event_name}' to {len(handlers)} handler(s)")
        for handler in handlers:
            try:
                await handler(event)
            except Exception as exc:
                logger.error(f"EventBus: handler '{handler.__qualname__}' raised {type(exc).__name__}: {exc}")

    async def publish_all(self, *events: DomainEvent) -> None:
        """Publish multiple events in order."""
        for event in events:
            await self.publish(event)

    def handler_count(self, event_type: Type[DomainEvent]) -> int:
        return len(self._handlers.get(event_type, []))

    def clear(self) -> None:
        self._handlers.clear()


# Module-level default bus instance — import and use directly for simple cases.
default_bus: EventBus = EventBus()
