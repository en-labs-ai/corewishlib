"""
Redis cache backend.

Values are serialised with ``pickle`` by default, so arbitrary Python objects
are storable. Pickle must only be used with a Redis instance you trust: anyone
who can write to it can execute code in your service when a value is read.
Pass ``serializer="json"`` to store JSON instead (safe, but limited to
JSON-compatible values).
"""

from __future__ import annotations

import json
import pickle
from typing import Any, Optional

from loguru import logger


class RedisBackend:
    """
    Redis-backed cache. Accepts an already-configured ``redis.asyncio.Redis`` client.

    Cache failures are logged and treated as a miss — a Redis outage degrades
    performance instead of taking the service down.

    Args:
        client: A ``redis.asyncio.Redis`` instance.
        key_prefix: Optional prefix prepended to every key.
        serializer: ``"pickle"`` (default) or ``"json"``.
    """

    def __init__(self, client: Any, key_prefix: str = "", serializer: str = "pickle") -> None:
        if serializer not in ("pickle", "json"):
            raise ValueError("serializer must be 'pickle' or 'json'")
        self._client = client
        self._prefix = key_prefix
        self._serializer = serializer

    def _k(self, key: str) -> str:
        return f"{self._prefix}{key}" if self._prefix else key

    def _dumps(self, value: Any) -> bytes:
        if self._serializer == "json":
            return json.dumps(value, default=str).encode("utf-8")
        return pickle.dumps(value)

    def _loads(self, raw: Any) -> Any:
        if self._serializer == "json":
            return json.loads(raw)
        if isinstance(raw, str):  # client created with decode_responses=True
            raise TypeError("pickle serializer needs a Redis client with decode_responses=False")
        return pickle.loads(raw)

    async def get(self, key: str) -> Optional[Any]:
        try:
            raw = await self._client.get(self._k(key))
            return self._loads(raw) if raw is not None else None
        except Exception as exc:
            logger.warning(f"Cache GET failed for '{key}': {exc}")
            return None

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        try:
            raw = self._dumps(value)
            await self._client.set(self._k(key), raw, ex=ttl or None)
        except Exception as exc:
            logger.warning(f"Cache SET failed for '{key}': {exc}")

    async def delete(self, key: str) -> None:
        try:
            await self._client.delete(self._k(key))
        except Exception as exc:
            logger.warning(f"Cache DELETE failed for '{key}': {exc}")

    async def delete_pattern(self, pattern: str) -> int:
        """Delete keys matching a glob pattern. Uses SCAN, so Redis is never blocked."""
        try:
            removed = 0
            batch = []
            async for key in self._client.scan_iter(match=self._k(pattern), count=500):
                batch.append(key)
                if len(batch) >= 500:
                    removed += await self._client.delete(*batch)
                    batch = []
            if batch:
                removed += await self._client.delete(*batch)
            return removed
        except Exception as exc:
            logger.warning(f"Cache DELETE_PATTERN failed for '{pattern}': {exc}")
            return 0

    async def exists(self, key: str) -> bool:
        try:
            return bool(await self._client.exists(self._k(key)))
        except Exception:
            return False

    async def clear(self) -> None:
        """Remove this cache's keys (only the prefixed ones when a prefix is set)."""
        if self._prefix:
            await self.delete_pattern("*")
        else:
            await self._client.flushdb()

    async def ping(self) -> bool:
        try:
            return bool(await self._client.ping())
        except Exception:
            return False
