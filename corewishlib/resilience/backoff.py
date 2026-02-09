"""
Exponential backoff and retry utilities.

Usage:
    exponential_backoff(retries=3)

    @retry_with_backoff(max_retries=5)
    def flaky_call():
        ...
"""

import asyncio
import functools
import time
from typing import Any, Callable, Optional, Tuple, Type

from loguru import logger


def exponential_backoff(
    retries: int,
    exception: Optional[Exception] = None,
    max_wait: int = 60,
    base: int = 2,
) -> float:
    """
    Sleep for a duration determined by exponential backoff.

    Args:
        retries: Current retry count (0-based).
        exception: Optional exception to log.
        max_wait: Maximum wait time in seconds.
        base: Base of the exponential.

    Returns:
        The actual wait time in seconds.
    """
    wait_time = min(base ** retries, max_wait)

    if exception is not None:
        logger.error(f"An error occurred, will retry in {wait_time}s: {exception}")
    else:
        logger.warning(f"Retrying in {wait_time}s (attempt {retries + 1})")

    time.sleep(wait_time)
    return wait_time


def retry_with_backoff(
    max_retries: int = 5,
    max_wait: int = 60,
    base: int = 2,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable] = None,
):
    """
    Decorator that retries a function with exponential backoff.
    Works for both sync and async functions.

    Args:
        max_retries: Maximum number of retry attempts.
        max_wait: Cap on backoff wait time.
        base: Exponential base.
        exceptions: Tuple of exception types to catch.
        on_retry: Optional callback ``(retries, exception) -> None``.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    last_exception = exc
                    if attempt < max_retries:
                        if on_retry:
                            on_retry(attempt, exc)
                        exponential_backoff(attempt, exc, max_wait=max_wait, base=base)
                    else:
                        logger.error(f"{func.__name__} failed after {max_retries + 1} attempts")
            raise last_exception

        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exception = exc
                    if attempt < max_retries:
                        if on_retry:
                            on_retry(attempt, exc)
                        wait_time = min(base ** attempt, max_wait)
                        logger.warning(
                            f"Retrying {func.__name__} in {wait_time}s "
                            f"(attempt {attempt + 1}/{max_retries}): {exc}"
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        logger.error(f"{func.__name__} failed after {max_retries + 1} attempts")
            raise last_exception

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return wrapper

    return decorator
