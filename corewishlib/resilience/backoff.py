"""
Exponential backoff and retry utilities.

Usage:
    exponential_backoff(retries=3)

    @retry_with_backoff(max_retries=5)
    def flaky_call():
        ...

    @retry_with_backoff(max_retries=3, exceptions=(ConnectionError, TimeoutError))
    async def flaky_async_call():
        ...
"""

import asyncio
import functools
import inspect
import random
import time
from typing import Callable, Optional, Tuple, Type

from loguru import logger


def backoff_delay(retries: int, max_wait: float = 60, base: float = 2, jitter: bool = False) -> float:
    """
    Compute the wait before retry number ``retries`` (0-based) without sleeping.

    With ``jitter`` the delay is drawn uniformly from ``[0, delay]`` ("full
    jitter"), which stops many clients that failed together from retrying in
    lockstep and overloading a recovering dependency.
    """
    delay = min(base ** retries, max_wait)
    return random.uniform(0, delay) if jitter else delay


def exponential_backoff(
    retries: int,
    exception: Optional[Exception] = None,
    max_wait: int = 60,
    base: int = 2,
    jitter: bool = False,
) -> float:
    """
    Sleep for a duration determined by exponential backoff.

    This call blocks the current thread — in async code use
    ``await asyncio.sleep(backoff_delay(...))`` instead.

    Args:
        retries: Current retry count (0-based).
        exception: Optional exception to log.
        max_wait: Maximum wait time in seconds.
        base: Base of the exponential.
        jitter: Randomise the wait (see ``backoff_delay``).

    Returns:
        The actual wait time in seconds.
    """
    wait_time = backoff_delay(retries, max_wait=max_wait, base=base, jitter=jitter)

    if exception is not None:
        logger.error(f"An error occurred, will retry in {wait_time:.1f}s: {exception}")
    else:
        logger.warning(f"Retrying in {wait_time:.1f}s (attempt {retries + 1})")

    time.sleep(wait_time)
    return wait_time


def retry_with_backoff(
    max_retries: int = 5,
    max_wait: int = 60,
    base: int = 2,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable] = None,
    jitter: bool = True,
):
    """
    Decorator that retries a function with exponential backoff.
    Works for both sync and async functions.

    Only retry operations that are safe to repeat (idempotent), and narrow
    ``exceptions`` to the transient failures you expect.

    Args:
        max_retries: Maximum number of retry attempts.
        max_wait: Cap on backoff wait time.
        base: Exponential base.
        exceptions: Tuple of exception types to catch.
        on_retry: Optional callback ``(retries, exception) -> None``.
        jitter: Randomise each wait to avoid synchronized retries (default on).
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt >= max_retries:
                        logger.error(f"{func.__name__} failed after {max_retries + 1} attempts")
                        raise
                    if on_retry:
                        on_retry(attempt, exc)
                    exponential_backoff(attempt, exc, max_wait=max_wait, base=base, jitter=jitter)

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    if attempt >= max_retries:
                        logger.error(f"{func.__name__} failed after {max_retries + 1} attempts")
                        raise
                    if on_retry:
                        on_retry(attempt, exc)
                    wait_time = backoff_delay(attempt, max_wait=max_wait, base=base, jitter=jitter)
                    logger.warning(
                        f"Retrying {func.__name__} in {wait_time:.1f}s "
                        f"(attempt {attempt + 1}/{max_retries}): {exc}"
                    )
                    await asyncio.sleep(wait_time)

        if inspect.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator
