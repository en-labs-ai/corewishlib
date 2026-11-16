"""
EventBus — the in-process pub/sub broker for domain events.

Design decisions:
  - Handlers registered per event type; a handler registered for a base
    class also receives its subclasses (subscribe to ``DomainEvent`` to
    observe everything, e.g. for auditing).
  - Async-first, but plain (sync) handlers are accepted too.
  - Error isolation: one failing handler never blocks others.
  - Ordered: handlers run sequentially within a single publish call
    to keep side effects predictable.
"""

from __future__ import annotations

import inspect
from collections import defaultdict
from typing import Any, Callable, DefaultDict, List, Type

from loguru import logger

from corewishlib.events.event import DomainEvent

EventHandler = Callable[[DomainEvent], Any]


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
            self.register(event_type, handler)
            return handler
        return decorator

    def register(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        """Programmatically register a handler (useful in DI containers)."""
        self._handlers[event_type].append(handler)
        logger.debug(f"EventBus: subscribed '{_name(handler)}' to '{event_type.__name__}'")

    def unsubscribe(self, event_type: Type[DomainEvent], handler: EventHandler) -> None:
        self._handlers[event_type] = [h for h in self._handlers[event_type] if h is not handler]

    def _handlers_for(self, event: DomainEvent) -> List[EventHandler]:
        """Handlers for the event's own type first, then for each base class."""
        handlers: List[EventHandler] = []
        for klass in type(event).__mro__:
            handlers.extend(self._handlers.get(klass, ()))
        return handlers

    async def publish(self, event: DomainEvent) -> None:
        """
        Dispatch *event* to all registered handlers sequentially.
        Errors in individual handlers are logged but do not propagate.
        """
        handlers = self._handlers_for(event)
        if not handlers:
            logger.debug(f"EventBus: no handlers for '{event.event_name}' — skipping")
            return

        logger.debug(f"EventBus: publishing '{event.event_name}' to {len(handlers)} handler(s)")
        for handler in handlers:
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    await result
            except Exception as exc:
                logger.exception(f"EventBus: handler '{_name(handler)}' raised {type(exc).__name__}: {exc}")

    async def publish_all(self, *events: DomainEvent) -> None:
        """Publish multiple events in order."""
        for event in events:
            await self.publish(event)

    def handler_count(self, event_type: Type[DomainEvent]) -> int:
        """Number of handlers registered for exactly *event_type*."""
        return len(self._handlers.get(event_type, []))

    def clear(self) -> None:
        self._handlers.clear()


def _name(handler: Any) -> str:
    return getattr(handler, "__qualname__", type(handler).__name__)


# Module-level default bus instance — import and use directly for simple cases.
default_bus: EventBus = EventBus()
