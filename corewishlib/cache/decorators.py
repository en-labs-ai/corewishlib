"""
Cache decorators — @cached and @invalidates.
These are the primary developer-facing API for function-level caching.
"""

from __future__ import annotations

import asyncio
import functools
from typing import Callable, Optional

from corewishlib.cache.key_builder import KeyBuilder
from corewishlib.cache.protocols import ICacheBackend

_default_key_builder = KeyBuilder()


def cached(
    backend: ICacheBackend,
    ttl: Optional[int] = 300,
    key_prefix: Optional[str] = None,
    key_builder: Optional[KeyBuilder] = None,
) -> Callable:
    """
    Decorator that caches the return value of an async function.

    Args:
        backend: Cache backend to use.
        ttl: Time-to-live in seconds. None = no expiry.
        key_prefix: Override auto-generated key with a custom prefix.
        key_builder: Custom KeyBuilder instance.

    Example::

        @cached(backend=cache_backend, ttl=60)
        async def get_user(user_id: str) -> dict:
            return await db.fetch_user(user_id)
    """
    builder = key_builder or _default_key_builder

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            key = (
                builder.build_custom(key_prefix, *args, *kwargs.values())
                if key_prefix
                else builder.build(func, args, kwargs)
            )
            cached_value = await backend.get(key)
            if cached_value is not None:
                return cached_value
            result = await func(*args, **kwargs)
            if result is not None:
                await backend.set(key, result, ttl)
            return result

        return wrapper

    return decorator


def invalidates(backend: ICacheBackend, pattern: str) -> Callable:
    """
    Decorator that deletes all cache keys matching *pattern* after the function runs.

    Example::

        @invalidates(backend=cache_backend, pattern="cwl:get_user:*")
        async def update_user(user_id: str, data: dict) -> None:
            await db.update_user(user_id, data)
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            await backend.delete_pattern(pattern)
            return result

        return wrapper

    return decorator
