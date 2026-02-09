"""
Simple Profiler for timing functions and requests.
Provides decorators and a context manager for lightweight performance measurement.

Usage:
    from corewishlib.profiler import profile_function, SimpleProfiler

    @profile_function
    def my_func():
        ...

    with SimpleProfiler("data_load"):
        load_data()
"""

import time
import functools
import tracemalloc
from typing import Optional
from loguru import logger


class SimpleProfiler:
    """Context manager that measures wall-clock time and optionally peak memory."""

    def __init__(self, name: str = "block", track_memory: bool = False):
        self.name = name
        self.track_memory = track_memory
        self.elapsed_ms: float = 0
        self.peak_memory_kb: Optional[float] = None

    def __enter__(self):
        if self.track_memory:
            tracemalloc.start()
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
        if self.track_memory:
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            self.peak_memory_kb = peak / 1024
            logger.info(f"[profiler] {self.name}: {self.elapsed_ms:.2f}ms, peak_mem={self.peak_memory_kb:.1f}KB")
        else:
            logger.info(f"[profiler] {self.name}: {self.elapsed_ms:.2f}ms")


def profile_function(func=None, *, name: str = None, track_memory: bool = False):
    """Decorator to profile sync or async functions."""
    def decorator(fn):
        label = name or fn.__qualname__

        if _is_coroutine_function(fn):
            @functools.wraps(fn)
            async def async_wrapper(*args, **kwargs):
                with SimpleProfiler(label, track_memory):
                    return await fn(*args, **kwargs)
            return async_wrapper
        else:
            @functools.wraps(fn)
            def sync_wrapper(*args, **kwargs):
                with SimpleProfiler(label, track_memory):
                    return fn(*args, **kwargs)
            return sync_wrapper

    if func is not None:
        return decorator(func)
    return decorator


def profile_request(func):
    """Decorator for FastAPI route handlers - logs request profiling."""
    return profile_function(func, name=f"request:{func.__qualname__}")


def _is_coroutine_function(fn):
    import asyncio
    return asyncio.iscoroutinefunction(fn)
