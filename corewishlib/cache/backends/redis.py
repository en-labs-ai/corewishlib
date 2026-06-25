"""
Redis cache backend.
Serialises values with pickle so arbitrary Python objects are storable.
"""

from __future__ import annotations

import pickle
from typing import Any, Optional

from loguru import logger


class RedisBackend:
    """
    Redis-backed cache. Accepts an already-configured redis.asyncio.Redis client.

    Args:
        client: A ``redis.asyncio.Redis`` instance.
        key_prefix: Optional prefix prepended to every key.
    """

    def __init__(self, client: Any, key_prefix: str = "") -> None:
        self._client = client
        self._prefix = key_prefix

    def _k(self, key: str) -> str:
        return f"{self._prefix}{key}" if self._prefix else key

    async def get(self, key: str) -> Optional[Any]:
        try:
            raw = await self._client.get(self._k(key))
            return pickle.loads(raw) if raw is not None else None
        except Exception as exc:
            logger.warning(f"Cache GET failed for '{key}': {exc}")
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        try:
            raw = pickle.dumps(value)
            if ttl:
                await self._client.setex(self._k(key), ttl, raw)
            else:
                await self._client.set(self._k(key), raw)
        except Exception as exc:
            logger.warning(f"Cache SET failed for '{key}': {exc}")

    async def delete(self, key: str) -> None:
        try:
            await self._client.delete(self._k(key))
        except Exception as exc:
            logger.warning(f"Cache DELETE failed for '{key}': {exc}")

    async def delete_pattern(self, pattern: str) -> int:
        try:
            full_pattern = self._k(pattern)
            keys = await self._client.keys(full_pattern)
            if keys:
                await self._client.delete(*keys)
            return len(keys)
        except Exception as exc:
            logger.warning(f"Cache DELETE_PATTERN failed for '{pattern}': {exc}")
            return 0

    async def exists(self, key: str) -> bool:
        try:
            return bool(await self._client.exists(self._k(key)))
        except Exception:
            return False

    async def clear(self) -> None:
        if self._prefix:
            await self.delete_pattern(f"{self._prefix}*")
        else:
            await self._client.flushdb()

    async def ping(self) -> bool:
        try:
            return await self._client.ping()
        except Exception:
            return False
