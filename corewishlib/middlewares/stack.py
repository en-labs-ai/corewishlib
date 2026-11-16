"""
MiddlewareStack - convenience helper to register all middlewares at once.
"""

from typing import List
from fastapi import FastAPI

from corewishlib.middlewares.auth import AuthMiddleware
from corewishlib.middlewares.compression import CompressionMiddleware
from corewishlib.middlewares.cors import CORSMiddleware
from corewishlib.middlewares.exception_handler import ExceptionHandlerMiddleware
from corewishlib.middlewares.health import HealthCheckMiddleware
from corewishlib.middlewares.logging import LoggingMiddleware
from corewishlib.middlewares.rate_limit import RateLimitMiddleware
from corewishlib.middlewares.request_id import RequestIDMiddleware
from corewishlib.middlewares.security_headers import SecurityHeadersMiddleware


class MiddlewareStack:
    """
    Register a standard set of middlewares on a FastAPI application.

    Example:
        MiddlewareStack.apply(app, cors=True, auth_keys=["my-key"], rate_limit_rpm=120)
    """

    @staticmethod
    def apply(
        app: FastAPI,
        # Health
        health: bool = True, health_path: str = "/health",
        service_name: str = "service", service_version: str = "1.0.0",
        # Logging
        logging: bool = True, log_excluded_paths: List[str] = None,
        # Exception handler
        exception_handler: bool = True, debug: bool = False,
        # CORS
        cors: bool = True, cors_origins: List[str] = None,
        cors_allow_credentials: bool = False,
        # Auth
        auth: bool = False, auth_keys: List[str] = None,
        auth_exempt: List[str] = None, auth_header: str = "X-API-Key",
        # Rate limit
        rate_limit: bool = False, rate_limit_rpm: int = 60,
        # Compression
        compression: bool = False, compression_min_size: int = 500,
        # Request ID / correlation
        request_id: bool = True, request_id_header: str = "X-Request-ID",
        # Security headers (nosniff, frame deny, ...; HSTS only when asked)
        security_headers: bool = False, hsts: bool = False,
    ):
        """Apply middlewares in correct order (outermost -> innermost)."""

        # Order: outermost runs first.  We add in reverse so they wrap correctly.
        if compression:
            app.add_middleware(CompressionMiddleware, minimum_size=compression_min_size)
        if rate_limit:
            app.add_middleware(RateLimitMiddleware, requests_per_minute=rate_limit_rpm)
        if auth:
            app.add_middleware(AuthMiddleware, api_keys=auth_keys or [],
                               exempt_paths=auth_exempt or ["/docs", "/redoc", "/openapi.json", health_path],
                               header_name=auth_header)
        if cors:
            app.add_middleware(CORSMiddleware, allow_origins=cors_origins or ["*"],
                               allow_credentials=cors_allow_credentials)
        if exception_handler:
            app.add_middleware(ExceptionHandlerMiddleware, debug=debug)
        if logging:
            app.add_middleware(LoggingMiddleware, excluded_paths=log_excluded_paths or [health_path, "/metrics"])
        if health:
            app.add_middleware(HealthCheckMiddleware, path=health_path,
                               service_name=service_name, version=service_version)
        if security_headers:
            app.add_middleware(SecurityHeadersMiddleware, hsts=hsts)
        if request_id:
            # Added last so it is outermost: every response (including health
            # and error responses) carries the correlation header.
            app.add_middleware(RequestIDMiddleware, header_name=request_id_header)
