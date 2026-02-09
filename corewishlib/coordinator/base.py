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
from loguru import logger


class BaseCoordinator(ABC):
    """Abstract base class for service coordinators with lifecycle management."""

    def __init__(self):
        self.running = False
        self._loop: asyncio.AbstractEventLoop = None

    @abstractmethod
    async def initialize(self):
        """Initialize all components (connections, consumers, etc.)."""
        ...

    @abstractmethod
    async def run(self):
        """Main run loop. Check `self.running` to know when to stop."""
        ...

    async def cleanup(self):
        """Override to release resources on shutdown."""
        pass

    async def _lifecycle(self):
        """Full lifecycle: init -> run -> cleanup."""
        try:
            self.running = True
            logger.info(f"{self.__class__.__name__} initializing...")
            await self.initialize()
            logger.info(f"{self.__class__.__name__} running...")
            await self.run()
        except asyncio.CancelledError:
            logger.info(f"{self.__class__.__name__} cancelled")
        except Exception as e:
            logger.error(f"{self.__class__.__name__} error: {e}")
        finally:
            self.running = False
            logger.info(f"{self.__class__.__name__} cleaning up...")
            await self.cleanup()
            logger.info(f"{self.__class__.__name__} stopped")

    def _signal_handler(self, sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        self.running = False

    def start(self):
        """Start the coordinator (blocks until shutdown)."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        asyncio.run(self._lifecycle())
