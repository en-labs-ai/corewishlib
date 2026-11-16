"""
Resilience policies for calls to remote dependencies (Polly-style).

``CircuitBreakerPolicy`` stops calling a dependency that keeps failing, so a
slow or dead downstream service cannot exhaust your own workers:

    CLOSED    -> calls pass through; consecutive failures are counted
    OPEN      -> calls fail immediately with CircuitOpenError
    HALF_OPEN -> after ``recovery_timeout`` one trial call is let through;
                 success closes the circuit, failure re-opens it

``with_timeout`` bounds how long an async call may take.

Usage:
    from corewishlib.resilience import CircuitBreakerPolicy, CircuitOpenError, with_timeout

    payments = CircuitBreakerPolicy(name="payments", failure_threshold=5, recovery_timeout=30)

    @payments
    @with_timeout(3)
    async def charge(order_id: str) -> dict:
        return await http.post(...)

    try:
        await charge("42")
    except CircuitOpenError:
        ...  # fail fast / serve a fallback

Note: this is the classic three-state breaker. The older
``corewishlib.resilience.CircuitBreaker`` is a connection health-checker with
reconnect logic and is kept unchanged.
"""

import asyncio
import functools
import inspect
import threading
import time
from enum import Enum
from typing import Callable, Tuple, Type

from loguru import logger


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    """Raised instead of calling the protected function while the circuit is open."""

    def __init__(self, name: str, retry_after: float):
        self.name = name
        self.retry_after = retry_after
        super().__init__(f"Circuit '{name}' is open; retry in {retry_after:.1f}s")


class CircuitBreakerPolicy:
    """
    Three-state circuit breaker usable as a decorator on sync or async functions.

    Args:
        name: Label used in logs and errors.
        failure_threshold: Consecutive failures that open the circuit.
        recovery_timeout: Seconds to stay open before allowing a trial call.
        exceptions: Exception types counted as failures. Anything else (e.g. a
            validation error) passes through without affecting the circuit.
    """

    def __init__(
        self,
        name: str = "default",
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        exceptions: Tuple[Type[BaseException], ...] = (Exception,),
    ) -> None:
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.exceptions = exceptions
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._opened_at = 0.0
        self._trial_in_flight = False
        self._lock = threading.Lock()  # state is tiny; a thread lock also covers sync callers

    @property
    def state(self) -> CircuitState:
        """Current state (reports HALF_OPEN once the recovery timeout has elapsed)."""
        with self._lock:
            if self._state is CircuitState.OPEN and self._recovery_elapsed():
                return CircuitState.HALF_OPEN
            return self._state

    def _recovery_elapsed(self) -> bool:
        return time.monotonic() - self._opened_at >= self.recovery_timeout

    def _before_call(self) -> None:
        with self._lock:
            if self._state is CircuitState.CLOSED:
                return
            if self._state is CircuitState.OPEN and self._recovery_elapsed():
                self._state = CircuitState.HALF_OPEN
                self._trial_in_flight = False
            if self._state is CircuitState.HALF_OPEN and not self._trial_in_flight:
                self._trial_in_flight = True  # exactly one trial call at a time
                return
            retry_after = max(0.0, self.recovery_timeout - (time.monotonic() - self._opened_at))
            raise CircuitOpenError(self.name, retry_after)

    def _on_success(self) -> None:
        with self._lock:
            if self._state is not CircuitState.CLOSED:
                logger.info(f"Circuit '{self.name}' closed (dependency recovered)")
            self._state = CircuitState.CLOSED
            self._failures = 0
            self._trial_in_flight = False

    def _on_failure(self) -> None:
        with self._lock:
            self._failures += 1
            self._trial_in_flight = False
            if self._state is CircuitState.HALF_OPEN or self._failures >= self.failure_threshold:
                if self._state is not CircuitState.OPEN:
                    logger.warning(
                        f"Circuit '{self.name}' opened after {self._failures} consecutive failure(s); "
                        f"retrying in {self.recovery_timeout}s"
                    )
                self._state = CircuitState.OPEN
                self._opened_at = time.monotonic()

    def reset(self) -> None:
        """Force the circuit closed (e.g. from an admin endpoint or in tests)."""
        with self._lock:
            self._state = CircuitState.CLOSED
            self._failures = 0
            self._trial_in_flight = False

    def __call__(self, func: Callable) -> Callable:
        if inspect.iscoroutinefunction(func):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                self._before_call()
                try:
                    result = await func(*args, **kwargs)
                except self.exceptions:
                    self._on_failure()
                    raise
                self._on_success()
                return result
            return async_wrapper

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            self._before_call()
            try:
                result = func(*args, **kwargs)
            except self.exceptions:
                self._on_failure()
                raise
            self._on_success()
            return result
        return wrapper


def with_timeout(seconds: float) -> Callable:
    """
    Decorator that cancels an async function taking longer than *seconds*.

    Raises the built-in ``TimeoutError`` (on every supported Python version).
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                # asyncio.TimeoutError only became an alias of TimeoutError in 3.11.
                raise TimeoutError(f"{func.__name__} timed out after {seconds}s") from None
        return wrapper
    return decorator
