"""
Async event loop helpers and task creation utilities.

Usage:
    run_coordinator(my_coordinator)
    task = create_task(some_coroutine())
    result = run_async(some_coroutine())
"""

import asyncio
from typing import Any, Coroutine

from loguru import logger


def run_coordinator(coordinator: Any) -> None:
    """
    Create a new event loop and run ``coordinator.start()`` until complete.

    Args:
        coordinator: Any object that exposes an async ``start()`` method.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(coordinator.start())
    except KeyboardInterrupt:
        logger.info("Coordinator interrupted by user")
    finally:
        loop.close()


def create_task(coro: Coroutine) -> asyncio.Task:
    """
    Create an asyncio Task from a coroutine.

    Args:
        coro: A coroutine object.

    Returns:
        The scheduled asyncio.Task.
    """
    try:
        return asyncio.create_task(coro)
    except RuntimeError:
        loop = asyncio.get_event_loop()
        return loop.create_task(coro)


def run_async(coro: Coroutine) -> Any:
    """
    Run a coroutine from synchronous code.

    If an event loop is already running, schedules via
    ``loop.create_task``; otherwise creates a new loop.

    Args:
        coro: A coroutine object.

    Returns:
        The coroutine's return value.
    """
    try:
        loop = asyncio.get_running_loop()
        return loop.create_task(coro)
    except RuntimeError:
        return asyncio.run(coro)
