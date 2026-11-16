"""
Async event loop helpers and task creation utilities.

Usage:
    run_coordinator(my_coordinator)
    task = create_task(some_coroutine())
    result = run_async(some_coroutine())
"""

import asyncio
import inspect
from typing import Any, Coroutine

from loguru import logger


def run_coordinator(coordinator: Any) -> None:
    """
    Run ``coordinator.start()`` until complete.

    Works with both styles: an async ``start()`` (awaited on a fresh event
    loop) and a blocking ``start()`` such as ``BaseCoordinator.start()``.

    Args:
        coordinator: Any object that exposes a ``start()`` method.
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        result = coordinator.start()
        if inspect.isawaitable(result):
            loop.run_until_complete(result)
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
        # No running loop: create one so the task can be scheduled on it.
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.create_task(coro)


def run_async(coro: Coroutine) -> Any:
    """
    Run a coroutine from synchronous code.

    If no event loop is running, the coroutine is run to completion and its
    return value is returned. If a loop is already running, the coroutine is
    scheduled and the pending ``asyncio.Task`` is returned instead (the value
    is not awaited to avoid blocking the running loop).

    Args:
        coro: A coroutine object.

    Returns:
        The coroutine's return value, or an ``asyncio.Task`` when called
        while an event loop is already running.
    """
    try:
        loop = asyncio.get_running_loop()
        return loop.create_task(coro)
    except RuntimeError:
        return asyncio.run(coro)
