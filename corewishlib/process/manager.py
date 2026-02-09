"""
Process Manager for multiprocessing-based applications.
Manages spawning, monitoring, and graceful shutdown of worker processes.

Usage:
    from corewishlib.process import ProcessManager
    pm = ProcessManager()
    pm.start_process("worker-1", target=my_worker_func, args=(config,))
    pm.shutdown_all()
"""

import multiprocessing
import signal
import time
from typing import Callable, Dict, Any, Optional

from loguru import logger


class ProcessManager:
    """Manages multiple worker processes with graceful shutdown support."""

    def __init__(self):
        self._processes: Dict[str, multiprocessing.Process] = {}
        self._shutdown_event = multiprocessing.Event()

    @property
    def shutdown_event(self) -> multiprocessing.Event:
        return self._shutdown_event

    def start_process(self, name: str, target: Callable, args: tuple = (), daemon: bool = True) -> multiprocessing.Process:
        """Start a named worker process."""
        proc = multiprocessing.Process(target=target, args=args, name=name, daemon=daemon)
        proc.start()
        self._processes[name] = proc
        logger.info(f"Started process '{name}' (pid={proc.pid})")
        return proc

    def stop_process(self, name: str, timeout: float = 10.0):
        """Stop a named worker process gracefully."""
        proc = self._processes.get(name)
        if not proc or not proc.is_alive():
            return
        proc.terminate()
        proc.join(timeout=timeout)
        if proc.is_alive():
            logger.warning(f"Force killing process '{name}' (pid={proc.pid})")
            proc.kill()
            proc.join(timeout=2)
        logger.info(f"Stopped process '{name}'")
        del self._processes[name]

    def shutdown_all(self, timeout: float = 15.0):
        """Signal shutdown and stop all managed processes."""
        self._shutdown_event.set()
        names = list(self._processes.keys())
        for name in names:
            self.stop_process(name, timeout=timeout)
        logger.info("All processes shut down")

    def alive_count(self) -> int:
        return sum(1 for p in self._processes.values() if p.is_alive())

    def status(self) -> Dict[str, Dict[str, Any]]:
        return {
            name: {"pid": p.pid, "alive": p.is_alive(), "exitcode": p.exitcode}
            for name, p in self._processes.items()
        }
