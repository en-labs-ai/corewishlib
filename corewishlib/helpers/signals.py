"""
Signal handler registration for graceful shutdown.

Usage:
    define_signal_handlers(on_shutdown)
"""

import platform
import signal
from typing import Callable

from loguru import logger


def define_signal_handlers(handler: Callable) -> None:
    """
    Register OS signal handlers for graceful shutdown.

    Registers SIGINT and SIGTERM on all platforms, plus SIGQUIT and
    SIGHUP on Unix-like systems.

    Args:
        handler: Function with signature ``(signum, frame) -> None``.
    """
    try:
        signal.signal(signal.SIGINT, handler)
        signal.signal(signal.SIGTERM, handler)

        if platform.system() != "Windows":
            signal.signal(signal.SIGQUIT, handler)
            signal.signal(signal.SIGHUP, handler)

        logger.debug("Signal handlers registered successfully")
    except Exception as exc:
        logger.warning(f"Couldn't define signal handlers: {exc}")
