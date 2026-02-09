"""
FPS (Frames Per Second) calculation utility.

Usage:
    fps = FPSCounter(interval=60, label="Inference")
    while True:
        do_work()
        fps.tick()
"""

import time
from loguru import logger


class FPSCounter:
    """Calculates average FPS over a rolling time window."""

    def __init__(self, interval=60, label="FPS"):
        self.interval = interval
        self.label = label
        self._count = 0
        self._start = time.time()

    def tick(self):
        """Record one frame/iteration. Logs the average FPS every interval."""
        self._count += 1
        elapsed = time.time() - self._start

        if elapsed >= self.interval:
            avg_fps = self._count / elapsed
            logger.debug(f"{self.label} Avg FPS: {avg_fps:.1f}")
            result = (self._count, avg_fps)
            self._count = 0
            self._start = time.time()
            return result

        return None

    def reset(self):
        """Reset the counter."""
        self._count = 0
        self._start = time.time()

    @property
    def current_fps(self):
        """Estimate current FPS without resetting."""
        elapsed = time.time() - self._start
        if elapsed <= 0:
            return 0.0
        return self._count / elapsed
