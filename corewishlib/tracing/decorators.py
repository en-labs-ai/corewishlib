"""
@traced decorator — wraps sync/async functions in an OpenTelemetry span.
Works even when opentelemetry is not installed (no-op fallback).
"""

from __future__ import annotations

import functools
from typing import Callable, Optional

from corewishlib.tracing.setup import get_tracer


def traced(
    span_name: Optional[str] = None,
    tracer_name: str = "corewishlib",
    attributes: Optional[dict] = None,
) -> Callable:
    """
    Decorator that creates a tracing span around a sync or async function.

    Args:
        span_name: Custom span name. Defaults to ``module.qualname``.
        tracer_name: Tracer identity string.
        attributes: Extra span attributes (key-value pairs).

    Example::

        @traced(attributes={"db.system": "postgresql"})
        async def fetch_user(user_id: str) -> dict:
            ...
    """
    def decorator(func: Callable) -> Callable:
        name = span_name or f"{func.__module__}.{func.__qualname__}"
        import asyncio

        if asyncio.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                tracer = get_tracer(tracer_name)
                with tracer.start_as_current_span(name) as span:
                    if span and attributes:
                        for k, v in attributes.items():
                            span.set_attribute(k, v)
                    return await func(*args, **kwargs)
            return async_wrapper
        else:
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                tracer = get_tracer(tracer_name)
                with tracer.start_as_current_span(name) as span:
                    if span and attributes:
                        for k, v in attributes.items():
                            span.set_attribute(k, v)
                    return func(*args, **kwargs)
            return sync_wrapper

    return decorator
