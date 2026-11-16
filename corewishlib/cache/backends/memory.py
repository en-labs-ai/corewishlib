"""
In-memory cache backend — ideal for tests and single-process development.

TTL is enforced on read (lazy eviction). An optional ``max_size`` bounds
memory: when full, the oldest entry is evicted (FIFO).

No lock is needed: every operation runs without an ``await`` inside, so it
is atomic with respect to the event loop.
"""

from __future__ import annotations

import fnmatch
import time
from typing import Any, Dict, Optional, Tuple


class MemoryBackend:
    """In-process TTL cache backed by a plain dict.

    Args:
        max_size: Maximum number of entries (``None`` = unbounded).
    """

    def __init__(self, max_size: Optional[int] = None) -> None:
        if max_size is not None and max_size < 1:
            raise ValueError("max_size must be >= 1")
        self._store: Dict[str, Tuple[Any, Optional[float]]] = {}
        self._max_size = max_size

    @staticmethod
    def _is_expired(expires_at: Optional[float]) -> bool:
        return expires_at is not None and time.monotonic() > expires_at

    def _evict(self) -> None:
        """Drop expired entries first, then the oldest ones, until under max_size."""
        if self._max_size is None or len(self._store) < self._max_size:
            return
        for key in [k for k, (_, exp) in self._store.items() if self._is_expired(exp)]:
            del self._store[key]
        while len(self._store) >= self._max_size:
            del self._store[next(iter(self._store))]

    async def get(self, key: str) -> Optional[Any]:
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
        if key not in self._store:
            self._evict()
        self._store[key] = (value, expires_at)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def delete_pattern(self, pattern: str) -> int:
        matched = [k for k in self._store if fnmatch.fnmatchcase(k, pattern)]
        for k in matched:
            del self._store[k]
        return len(matched)

    async def exists(self, key: str) -> bool:
        return await self.get(key) is not None

    async def clear(self) -> None:
        self._store.clear()

    async def ping(self) -> bool:
        return True
