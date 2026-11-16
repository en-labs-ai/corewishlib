"""
In-Memory Rate Limiting Middleware.
Token bucket algorithm per client (IP address by default).

The buckets live in process memory: with several workers/replicas each one
enforces its own limit. Use it as a safety net; put a shared limiter
(gateway, Redis) in front for strict global quotas.
"""

import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Callable, List, Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Token-bucket rate limiter per client.

    Every response carries ``X-RateLimit-Limit`` / ``X-RateLimit-Remaining``;
    rejected requests get HTTP 429 with ``Retry-After``.

    Args:
        app: ASGI application.
        requests_per_minute: Max requests per minute per client.
        exempt_paths: Path prefixes that bypass rate limiting.
        key_func: ``callable(request) -> str`` choosing the bucket (e.g. an API
            key or user id). Defaults to the client IP.
        trust_forwarded_for: Use the first ``X-Forwarded-For`` address as the
            client IP. Enable only behind a proxy you control — otherwise
            clients can spoof the header to dodge the limit.
    """

    # Buckets idle longer than this are evicted to keep memory bounded.
    _IDLE_EVICT_SECONDS = 600.0
    _EVICT_INTERVAL_SECONDS = 60.0

    def __init__(
        self,
        app,
        requests_per_minute: int = 60,
        exempt_paths: List[str] = None,
        key_func: Optional[Callable[[Request], str]] = None,
        trust_forwarded_for: bool = False,
    ):
        super().__init__(app)
        self.rate = requests_per_minute / 60.0  # tokens per second
        self.max_tokens = float(requests_per_minute)
        self.exempt_paths = exempt_paths or ["/health"]
        self.key_func = key_func
        self.trust_forwarded_for = trust_forwarded_for
        self._buckets: dict = defaultdict(lambda: {"tokens": self.max_tokens, "ts": time.monotonic()})
        self._last_evict = time.monotonic()

    def _client_key(self, request: Request) -> str:
        if self.key_func is not None:
            return str(self.key_func(request))
        if self.trust_forwarded_for:
            forwarded = request.headers.get("x-forwarded-for")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _evict_stale(self, now: float) -> None:
        """Drop buckets for clients that have been idle, so memory stays bounded."""
        if now - self._last_evict < self._EVICT_INTERVAL_SECONDS:
            return
        self._last_evict = now
        stale = [ip for ip, bucket in self._buckets.items() if now - bucket["ts"] > self._IDLE_EVICT_SECONDS]
        for ip in stale:
            del self._buckets[ip]

    def _check(self, ip: str) -> bool:
        now = time.monotonic()
        self._evict_stale(now)
        bucket = self._buckets[ip]
        elapsed = now - bucket["ts"]
        bucket["tokens"] = min(self.max_tokens, bucket["tokens"] + elapsed * self.rate)
        bucket["ts"] = now
        if bucket["tokens"] >= 1:
            bucket["tokens"] -= 1
            return True
        return False

    def _retry_after_seconds(self, ip: str) -> int:
        """Seconds until the client's bucket accrues one full token."""
        tokens = self._buckets[ip]["tokens"]
        missing = max(0.0, 1.0 - tokens)
        return max(1, int(missing / self.rate) + 1) if self.rate > 0 else 60

    def _limit_headers(self, ip: str) -> dict:
        return {
            "X-RateLimit-Limit": str(int(self.max_tokens)),
            "X-RateLimit-Remaining": str(int(self._buckets[ip]["tokens"])),
        }

    async def dispatch(self, request, call_next):
        if any(request.url.path.startswith(p) for p in self.exempt_paths):
            return await call_next(request)

        ip = self._client_key(request)
        if self._check(ip):
            response = await call_next(request)
            response.headers.update(self._limit_headers(ip))
            return response

        retry_after = self._retry_after_seconds(ip)
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": str(retry_after), **self._limit_headers(ip)},
            content={
                "success": False, "error_code": 429,
                "message": "Rate limit exceeded",
                "detail": "Too many requests. Please retry later.",
                "path": request.url.path,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
