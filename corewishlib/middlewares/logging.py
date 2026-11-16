"""
Request / Response Logging Middleware.
Logs method, path, status code, and latency for every request.
"""

import time
from typing import List
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger

from corewishlib.middlewares.request_id import get_request_id


class LoggingMiddleware(BaseHTTPMiddleware):
    """Logs every HTTP request and response with timing information."""

    def __init__(self, app, excluded_paths: List[str] = None, log_request_body: bool = False):
        super().__init__(app)
        self.excluded_paths = excluded_paths or ["/health", "/metrics"]
        self.log_request_body = log_request_body

    async def dispatch(self, request, call_next):
        if any(request.url.path.startswith(p) for p in self.excluded_paths):
            return await call_next(request)

        start = time.perf_counter()
        method = request.method
        path = request.url.path
        client = request.client.host if request.client else "unknown"
        request_id = get_request_id()
        if request_id:
            # Correlation id (set by RequestIDMiddleware) so one request can be
            # followed across log lines and services.
            client = f"{client} [{request_id}]"

        try:
            response = await call_next(request)
            latency = (time.perf_counter() - start) * 1000

            if response.status_code >= 500:
                logger.error(f"{method} {path} -> {response.status_code} ({latency:.1f}ms) from {client}")
            elif response.status_code >= 400:
                logger.warning(f"{method} {path} -> {response.status_code} ({latency:.1f}ms) from {client}")
            else:
                logger.info(f"{method} {path} -> {response.status_code} ({latency:.1f}ms) from {client}")

            return response
        except Exception as exc:
            latency = (time.perf_counter() - start) * 1000
            logger.error(f"{method} {path} -> EXCEPTION ({latency:.1f}ms) from {client}: {exc}")
            raise
