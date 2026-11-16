"""
CacheService — the single entry point for all cache operations.
Depends on ICacheBackend (abstraction), not on any concrete backend.
Follows Single Responsibility: caching logic only, no serialisation details.
"""

from __future__ import annotations

import inspect
from typing import Any, Optional

from loguru import logger

from corewishlib.cache.protocols import ICacheBackend


class CacheService:
    """
    High-level cache service. Inject any ICacheBackend-compatible backend.

    Args:
        backend: Concrete backend (RedisBackend, MemoryBackend, or custom).
        default_ttl: Default TTL in seconds (None = no expiry).

    Example::

        service = CacheService(RedisBackend(redis_client), default_ttl=300)
        await service.set("user:1", user_data)
        data = await service.get("user:1")
    """

    def __init__(self, backend: ICacheBackend, default_ttl: Optional[int] = 300) -> None:
        self._backend = backend
        self._default_ttl = default_ttl

    async def get(self, key: str) -> Optional[Any]:
        value = await self._backend.get(key)
        if value is not None:
            logger.debug(f"Cache HIT: {key}")
        return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = ...) -> None:  # type: ignore[assignment]
        resolved_ttl = self._default_ttl if ttl is ... else ttl
        await self._backend.set(key, value, resolved_ttl)
        logger.debug(f"Cache SET: {key} (ttl={resolved_ttl}s)")

    async def delete(self, key: str) -> None:
        await self._backend.delete(key)
        logger.debug(f"Cache DELETE: {key}")

    async def invalidate(self, pattern: str) -> int:
        """Delete all keys matching a glob pattern. Returns count of removed keys."""
        count = await self._backend.delete_pattern(pattern)
        logger.debug(f"Cache INVALIDATE pattern='{pattern}': {count} keys removed")
        return count

    async def get_or_set(self, key: str, factory, ttl: Optional[int] = ...) -> Any:  # type: ignore[assignment]
        """Return cached value or call *factory* (sync or async) and cache its result."""
        cached = await self._backend.get(key)
        if cached is not None:
            return cached
        value = factory()
        if inspect.isawaitable(value):  # async factory, or a lambda returning a coroutine
            value = await value
        await self.set(key, value, ttl)
        return value

    async def exists(self, key: str) -> bool:
        """Return True when the key is present in the cache."""
        return await self._backend.exists(key)

    async def health_check(self) -> bool:
        return await self._backend.ping()
