"""
Simple circuit-breaker pattern for connection health checking.

Usage:
    cb = CircuitBreaker(
        connect_fn=create_connection,
        health_check_fn=check_connection,
    )
    conn = cb.ensure_healthy()
"""

import time
from loguru import logger


class CircuitBreaker:
    """
    Monitors a connection and triggers reconnection when it becomes unhealthy.

    Args:
        connect_fn: Callable that returns a new connection object.
        health_check_fn: Callable(connection) -> bool that checks health.
        max_retries: Max consecutive reconnection attempts.
        cooldown: Seconds between reconnection attempts.
    """

    def __init__(self, connect_fn, health_check_fn, max_retries=3, cooldown=5):
        self.connect_fn = connect_fn
        self.health_check_fn = health_check_fn
        self.max_retries = max_retries
        self.cooldown = cooldown
        self._connection = None
        self._consecutive_failures = 0

    @property
    def connection(self):
        return self._connection

    def is_healthy(self) -> bool:
        if self._connection is None:
            return False
        try:
            return self.health_check_fn(self._connection)
        except Exception:
            return False

    def ensure_healthy(self):
        """Return a healthy connection, reconnecting if necessary."""
        if self.is_healthy():
            self._consecutive_failures = 0
            return self._connection

        logger.warning("Connection unhealthy, attempting reconnection...")
        for attempt in range(1, self.max_retries + 1):
            try:
                self._connection = self.connect_fn()
                if self.is_healthy():
                    self._consecutive_failures = 0
                    logger.info(f"Reconnected successfully on attempt {attempt}")
                    return self._connection
            except Exception as e:
                logger.error(f"Reconnection attempt {attempt}/{self.max_retries} failed: {e}")

            self._consecutive_failures += 1
            if attempt < self.max_retries:
                time.sleep(self.cooldown)

        raise ConnectionError(
            f"Failed to establish healthy connection after {self.max_retries} attempts"
        )

    def reset(self):
        """Close the current connection and reset state."""
        try:
            if self._connection is not None and hasattr(self._connection, "close"):
                self._connection.close()
        except Exception as e:
            logger.warning(f"Error closing connection during reset: {e}")
        finally:
            self._connection = None
            self._consecutive_failures = 0
