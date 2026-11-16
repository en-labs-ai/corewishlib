"""
Base Coordinator for long-running service orchestration.
Provides a skeleton for initializing components, running the main loop,
and handling graceful shutdown.

Usage:
    from corewishlib.coordinator import BaseCoordinator

    class MyCoordinator(BaseCoordinator):
        async def initialize(self):
            # set up connections, consumers, etc.
            ...

        async def run(self):
            # main work loop
            while self.running:
                await self.process_messages()

        async def cleanup(self):
            # close connections
            ...

    coordinator = MyCoordinator()
    coordinator.start()
"""

import asyncio
import signal
from abc import ABC, abstractmethod
from typing import Optional

from loguru import logger


class BaseCoordinator(ABC):
    """Abstract base class for service coordinators with lifecycle management.

    Shutdown: SIGINT/SIGTERM (or ``stop()``) sets ``self.running = False`` and
    wakes ``wait_for_stop()``. If ``run()`` has still not returned after
    ``shutdown_timeout`` seconds it is cancelled, so a loop blocked on I/O
    cannot keep the process alive forever.

    A failure in ``initialize()`` or ``run()`` is re-raised from ``start()``
    after cleanup, so the process exits non-zero and the orchestrator
    (Kubernetes, systemd, ...) can restart it.
    """

    # Class-level defaults keep subclasses working even if they override
    # __init__ without calling super().__init__().
    running = False
    shutdown_timeout = 30.0
    _loop: Optional[asyncio.AbstractEventLoop] = None
    _stop_event: Optional[asyncio.Event] = None

    def __init__(self, shutdown_timeout: float = 30.0):
        self.running = False
        self.shutdown_timeout = shutdown_timeout

    @abstractmethod
    async def initialize(self):
        """Initialize all components (connections, consumers, etc.)."""
        ...

    @abstractmethod
    async def run(self):
        """Main run loop. Check ``self.running`` (or await ``wait_for_stop()``) to know when to stop."""
        ...

    async def cleanup(self):
        """Override to release resources on shutdown."""
        pass

    async def wait_for_stop(self) -> None:
        """Block until shutdown is requested — handy for event-driven ``run()`` bodies."""
        await self._stop_event.wait()

    def stop(self) -> None:
        """Request a graceful shutdown. Safe to call from any thread or signal handler."""
        self.running = False
        if self._loop is not None and self._stop_event is not None:
            self._loop.call_soon_threadsafe(self._stop_event.set)

    async def _lifecycle(self):
        """Full lifecycle: init -> run -> cleanup."""
        name = self.__class__.__name__
        self._loop = asyncio.get_running_loop()
        self._stop_event = asyncio.Event()
        self.running = True
        try:
            logger.info(f"{name} initializing...")
            await self.initialize()
            logger.info(f"{name} running...")
            await self._run_until_stopped()
        except asyncio.CancelledError:
            logger.info(f"{name} cancelled")
        except Exception:
            logger.exception(f"{name} failed")
            raise
        finally:
            self.running = False
            logger.info(f"{name} cleaning up...")
            try:
                await self.cleanup()
            except Exception:
                logger.exception(f"{name} cleanup failed")
            logger.info(f"{name} stopped")

    async def _run_until_stopped(self) -> None:
        """Run ``run()``; after a stop request give it ``shutdown_timeout`` to finish."""
        run_task = asyncio.ensure_future(self.run())
        stop_task = asyncio.ensure_future(self._stop_event.wait())
        try:
            await asyncio.wait({run_task, stop_task}, return_when=asyncio.FIRST_COMPLETED)
            if not run_task.done():
                done, _ = await asyncio.wait({run_task}, timeout=self.shutdown_timeout)
                if not done:
                    logger.warning(f"run() did not stop within {self.shutdown_timeout}s — cancelling")
                    run_task.cancel()
            await run_task  # propagate run()'s exception / cancellation
        finally:
            stop_task.cancel()

    def _signal_handler(self, sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        self.stop()

    def start(self):
        """Start the coordinator (blocks until shutdown)."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        asyncio.run(self._lifecycle())
