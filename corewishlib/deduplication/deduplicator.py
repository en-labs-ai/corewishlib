"""
Notification Deduplication with time-window suppression.
Prevents duplicate notifications from being sent within a configurable time window.

Usage:
    from corewishlib.deduplication import NotificationDeduplicator
    dedup = NotificationDeduplicator(window_seconds=300)
    if dedup.should_send("camera-1", "motion_detected"):
        send_notification(...)
"""

import time
import threading
from typing import Dict, Tuple
from loguru import logger


class NotificationDeduplicator:
    """
    Deduplicates notifications by key within a sliding time window.

    Args:
        window_seconds: Minimum seconds between duplicate notifications for the same key.
    """

    def __init__(self, window_seconds: float = 300.0):
        self.window = window_seconds
        self._sent: Dict[str, float] = {}
        self._lock = threading.Lock()

    def _make_key(self, *parts: str) -> str:
        return ":".join(str(p) for p in parts)

    def should_send(self, *key_parts: str) -> bool:
        """Return True if this notification should be sent (not a duplicate within the window)."""
        key = self._make_key(*key_parts)
        now = time.time()
        with self._lock:
            last = self._sent.get(key)
            if last is not None and (now - last) < self.window:
                return False
            self._sent[key] = now
            return True

    def reset(self, *key_parts: str):
        """Reset the deduplication timer for a specific key."""
        key = self._make_key(*key_parts)
        with self._lock:
            self._sent.pop(key, None)

    def cleanup(self):
        """Remove expired entries to free memory."""
        now = time.time()
        with self._lock:
            expired = [k for k, ts in self._sent.items() if (now - ts) >= self.window]
            for k in expired:
                del self._sent[k]
            if expired:
                logger.debug(f"Deduplicator cleanup: removed {len(expired)} expired entries")
