"""
@on_event decorator — registers handlers on the default event bus.
Use this when you don't want to pass the bus instance explicitly.
"""

from __future__ import annotations

from typing import Callable, Type

from corewishlib.events.bus import default_bus
from corewishlib.events.event import DomainEvent


def on_event(event_type: Type[DomainEvent], bus=None) -> Callable:
    """
    Class or function decorator that subscribes the handler to *event_type*.

    Args:
        event_type: The DomainEvent subclass to listen for.
        bus: EventBus instance. Defaults to the module-level ``default_bus``.

    Example::

        @on_event(OrderPlaced)
        async def notify_warehouse(event: OrderPlaced) -> None:
            await warehouse_api.notify(event.order_id)
    """
    target_bus = bus or default_bus

    def decorator(handler: Callable) -> Callable:
        target_bus.register(event_type, handler)
        return handler

    return decorator
