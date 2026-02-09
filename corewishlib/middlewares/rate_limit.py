"""
In-Memory Rate Limiting Middleware.
Token bucket algorithm per client IP.
"""

import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import List
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Token-bucket rate limiter per client IP.

    Args:
        app: ASGI application.
        requests_per_minute: Max requests per minute per IP.
        exempt_paths: Paths that bypass rate limiting.
    """

    def __init__(self, app, requests_per_minute: int = 60, exempt_paths: List[str] = None):
        super().__init__(app)
        self.rate = requests_per_minute / 60.0  # tokens per second
        self.max_tokens = float(requests_per_minute)
        self.exempt_paths = exempt_paths or ["/health"]
        self._buckets: dict = defaultdict(lambda: {"tokens": self.max_tokens, "ts": time.monotonic()})

    def _check(self, ip: str) -> bool:
        bucket = self._buckets[ip]
        now = time.monotonic()
        elapsed = now - bucket["ts"]
        bucket["tokens"] = min(self.max_tokens, bucket["tokens"] + elapsed * self.rate)
        bucket["ts"] = now
        if bucket["tokens"] >= 1:
            bucket["tokens"] -= 1
            return True
        return False

    async def dispatch(self, request, call_next):
        if any(request.url.path.startswith(p) for p in self.exempt_paths):
            return await call_next(request)

        ip = request.client.host if request.client else "unknown"
        if self._check(ip):
            return await call_next(request)

        return JSONResponse(status_code=429, content={
            "success": False, "error_code": 429,
            "message": "Rate limit exceeded",
            "detail": "Too many requests. Please retry later.",
            "path": request.url.path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
