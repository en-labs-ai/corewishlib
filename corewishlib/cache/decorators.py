"""
Cache decorators — @cached and @invalidates.
These are the primary developer-facing API for function-level caching.
"""

from __future__ import annotations

import asyncio
import functools
from typing import Callable, Dict, Optional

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

    Concurrent calls for the same key wait for the first one instead of all
    hitting the underlying function (cache-stampede protection, per process).
    ``None`` results are not cached.

    Args:
        backend: Cache backend to use.
        ttl: Time-to-live in seconds. None = no expiry.
        key_prefix: Override auto-generated key with a custom prefix.
        key_builder: Custom KeyBuilder instance.

    Example::

        @cached(backend=cache_backend, ttl=60)
        async def get_user(user_id: str) -> dict:
            return await db.fetch_user(user_id)

        await get_user("42")              # miss -> calls the function
        await get_user("42")              # hit
        await get_user.invalidate("42")   # drop that one entry
        await get_user.invalidate_all()   # drop every entry of this function
    """
    builder = key_builder or _default_key_builder

    def decorator(func: Callable) -> Callable:
        locks: Dict[str, asyncio.Lock] = {}

        def make_key(args, kwargs) -> str:
            if key_prefix:
                return builder.build_custom(key_prefix, *args, *kwargs.values())
            return builder.build(func, args, kwargs)

        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            key = make_key(args, kwargs)
            cached_value = await backend.get(key)
            if cached_value is not None:
                return cached_value

            lock = locks.setdefault(key, asyncio.Lock())
            try:
                async with lock:
                    # Another caller may have filled the cache while we waited.
                    cached_value = await backend.get(key)
                    if cached_value is not None:
                        return cached_value
                    result = await func(*args, **kwargs)
                    if result is not None:
                        await backend.set(key, result, ttl)
                    return result
            finally:
                if not lock.locked():
                    locks.pop(key, None)

        async def invalidate(*args, **kwargs) -> None:
            """Remove the cache entry for exactly these call arguments."""
            await backend.delete(make_key(args, kwargs))

        async def invalidate_all() -> int:
            """Remove every cache entry created by this function."""
            prefix = builder.build_custom(key_prefix) if key_prefix else builder.prefix_for(func)
            await backend.delete(prefix)  # the no-argument entry of a key_prefix cache
            return await backend.delete_pattern(f"{prefix}:*")

        wrapper.invalidate = invalidate  # type: ignore[attr-defined]
        wrapper.invalidate_all = invalidate_all  # type: ignore[attr-defined]
        return wrapper

    return decorator


def invalidates(backend: ICacheBackend, pattern: str) -> Callable:
    """
    Decorator that deletes all cache keys matching *pattern* after the function runs.

    Example::

        @invalidates(backend=cache_backend, pattern="cwl:myapp.users.get_user:*")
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
