"""
Health Check Middleware.
Intercepts health check requests at a configurable path and returns system status.
"""

import platform
import sys
from datetime import datetime, timezone
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


class HealthCheckMiddleware(BaseHTTPMiddleware):
    """Returns a health check JSON response when the configured path is hit."""

    def __init__(self, app, path: str = "/health", service_name: str = "service", version: str = "1.0.0"):
        super().__init__(app)
        self.path = path
        self.service_name = service_name
        self.version = version
        self._start_time = datetime.now(timezone.utc)

    async def dispatch(self, request, call_next):
        if request.url.path == self.path:
            return self._health_response()
        return await call_next(request)

    def _health_response(self) -> JSONResponse:
        now = datetime.now(timezone.utc)
        uptime = (now - self._start_time).total_seconds()
        return JSONResponse(content={
            "status": "healthy",
            "service": self.service_name,
            "version": self.version,
            "uptime_seconds": round(uptime, 1),
            "python_version": sys.version,
            "platform": platform.platform(),
            "timestamp": now.isoformat(),
        })
