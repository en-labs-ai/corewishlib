"""
Generic retry queue for failed operations.

Usage:
    queue = RetryQueue()
    queue.add("my_exchange", message_body)
    queue.process(publish_fn=my_publish)
"""

from collections import deque
from datetime import datetime
from typing import List, Callable, Optional
from loguru import logger


class FailedMessage:
    """Represents a failed message/operation awaiting retry."""

    def __init__(self, key, payload, retry_count=0, last_attempt=None, max_retries=3):
        self.key = key
        self.payload = payload
        self.retry_count = retry_count
        self.last_attempt = last_attempt
        self.max_retries = max_retries

    def __eq__(self, other):
        if not isinstance(other, FailedMessage):
            return False
        return self.key == other.key and self.payload == other.payload

    def __hash__(self):
        return hash((self.key, self.payload))


class RetryQueue:
    """
    In-memory retry queue with configurable intervals.

    Args:
        max_queue_size: Maximum number of messages in the queue.
        retry_intervals: List of seconds between retries.
        check_interval: Minimum seconds between processing passes.
    """

    def __init__(self, max_queue_size=1000, retry_intervals=None, check_interval=15):
        self.queue = deque(maxlen=max_queue_size)
        self.retry_intervals = retry_intervals or [10, 30, 60]
        self.last_check = datetime.now()
        self.check_interval = check_interval

    def add(self, key, payload, max_retries=3):
        """Add a failed message to the retry queue (skips duplicates)."""
        temp = FailedMessage(key=key, payload=payload, max_retries=max_retries)
        if temp in self.queue:
            return
        self.queue.append(temp)
        logger.warning(f"Added message to retry queue for key={key}. Size: {len(self.queue)}")

    def get_ready(self) -> List[FailedMessage]:
        """Return messages that are due for retry."""
        now = datetime.now()
        ready = []
        expired = []

        for msg in self.queue:
            if msg.retry_count >= msg.max_retries:
                expired.append(msg)
                continue

            interval_idx = min(msg.retry_count, len(self.retry_intervals) - 1)
            interval = self.retry_intervals[interval_idx]

            if msg.last_attempt is None or (now - msg.last_attempt).total_seconds() >= interval:
                ready.append(msg)

        for msg in expired:
            try:
                self.queue.remove(msg)
            except ValueError:
                pass

        return ready

    def remove(self, msg):
        try:
            self.queue.remove(msg)
        except ValueError:
            pass

    def process(self, publish_fn: Callable):
        """Process the retry queue: re-send ready messages via *publish_fn*."""
        now = datetime.now()
        if (now - self.last_check).total_seconds() < self.check_interval:
            return
        self.last_check = now

        ready = self.get_ready()
        for msg in ready:
            try:
                publish_fn(msg.key, msg.payload)
                self.remove(msg)
                logger.info(f"Retry succeeded for key={msg.key}")
            except Exception as e:
                msg.retry_count += 1
                msg.last_attempt = now
                logger.warning(f"Retry {msg.retry_count} failed for key={msg.key}: {e}")
                if msg.retry_count >= msg.max_retries:
                    self.remove(msg)

    @property
    def size(self):
        return len(self.queue)

    def clear(self):
        n = len(self.queue)
        self.queue.clear()
        return n
