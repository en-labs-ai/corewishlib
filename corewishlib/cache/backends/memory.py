"""
In-memory cache backend — ideal for tests and single-process development.
Thread-safe via asyncio lock. TTL enforced on read (lazy eviction).
"""

from __future__ import annotations

import asyncio
import fnmatch
import time
from typing import Any, Dict, Optional, Tuple


class MemoryBackend:
    """In-process TTL cache backed by a plain dict."""

    def __init__(self) -> None:
        self._store: Dict[str, Tuple[Any, Optional[float]]] = {}
        self._lock = asyncio.Lock()

    def _is_expired(self, expires_at: Optional[float]) -> bool:
        return expires_at is not None and time.monotonic() > expires_at

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if self._is_expired(expires_at):
                del self._store[key]
                return None
            return value

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        expires_at = time.monotonic() + ttl if ttl else None
        async with self._lock:
            self._store[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        async with self._lock:
            self._store.pop(key, None)

    async def delete_pattern(self, pattern: str) -> int:
        async with self._lock:
            matched = [k for k in self._store if fnmatch.fnmatch(k, pattern)]
            for k in matched:
                del self._store[k]
            return len(matched)

    async def exists(self, key: str) -> bool:
        return await self.get(key) is not None

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()

    async def ping(self) -> bool:
        return True
