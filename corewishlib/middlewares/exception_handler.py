"""
Global Exception Handling Middleware.
Catches all exceptions and returns standardized JSON error responses.
"""

import inspect
import traceback
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from loguru import logger
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from corewishlib.exceptions import CommonException
from corewishlib.middlewares.request_id import get_request_id


class ExceptionHandlerMiddleware(BaseHTTPMiddleware):
    """
    Global exception handler - catches everything, returns structured JSON.

    Response body::

        {"success": false, "error_code": 404, "message": "...", "detail": "...",
         "path": "...", "timestamp": "...", "request_id": "...", "errors": [...]}

    ``request_id`` is present when ``RequestIDMiddleware`` is installed, and
    ``errors`` when the exception carries structured details (e.g. one entry
    per invalid field from ``ValidationException``).

    Unexpected exceptions (HTTP 500) are logged with their traceback; the
    response only exposes the message and traceback when ``debug=True``.

    Args:
        app: ASGI application.
        debug: Include traceback in error responses.
        custom_handlers: Dict of ExceptionType -> callable(exc, request) -> JSONResponse.
    """

    def __init__(self, app, debug: bool = False, custom_handlers: dict = None):
        super().__init__(app)
        self.debug = debug
        self.custom_handlers = custom_handlers or {}

    async def dispatch(self, request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:
            for exc_type, handler in self.custom_handlers.items():
                if isinstance(exc, exc_type):
                    result = handler(exc, request)
                    if inspect.isawaitable(result):
                        result = await result
                    return result
            return self._handle(exc, str(request.url))

    def _handle(self, exc: Exception, path: str) -> JSONResponse:
        # CommonException hierarchy
        if isinstance(exc, CommonException):
            if exc.status_code >= 500:
                logger.error(f"{type(exc).__name__} on {path}: {exc.detail}")
            return self._response(
                exc.status_code, exc.detail, exc.detail, path,
                error_code=exc.error_code, errors=getattr(exc, "errors", None),
            )

        mapping = {
            HTTPException: lambda e: (e.status_code, "HTTP error", e.detail),
            RequestValidationError: lambda e: (422, "Validation failed", str(e)),
            ValidationError: lambda e: (422, "Data validation failed", str(e)),
            ValueError: lambda e: (400, "Invalid value", str(e)),
            KeyError: lambda e: (400, "Missing required field", str(e)),
            FileNotFoundError: lambda e: (404, "File not found", str(e)),
            PermissionError: lambda e: (403, "Permission denied", str(e)),
            TimeoutError: lambda e: (408, "Request timeout", str(e)),
            ConnectionError: lambda e: (503, "Service unavailable", str(e)),
        }

        for exc_type, extractor in mapping.items():
            if isinstance(exc, exc_type):
                code, msg, detail = extractor(exc)
                # These built-ins often signal a bug rather than bad input, so
                # keep the traceback in the logs even though the client gets a 4xx.
                logger.opt(exception=exc).warning(f"{type(exc).__name__} on {path} -> HTTP {code}")
                return self._response(code, msg, detail, path)

        logger.opt(exception=exc).error(f"Unhandled {type(exc).__name__} on {path}")
        return self._response(
            500, "Internal Server Error",
            str(exc) if self.debug else "An unexpected error occurred",
            path, tb="".join(traceback.format_exception(type(exc), exc, exc.__traceback__)) if self.debug else None,
        )

    def _response(
        self, status: int, message: str, detail: Any, path: str,
        tb: Optional[str] = None, error_code: Optional[int] = None, errors: Optional[list] = None,
    ) -> JSONResponse:
        body: Dict[str, Any] = {
            "success": False, "error_code": error_code or status, "message": message,
            "detail": detail, "path": path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        request_id = get_request_id()
        if request_id:
            body["request_id"] = request_id
        if errors:
            body["errors"] = errors
        if tb:
            body["traceback"] = tb
        return JSONResponse(status_code=status, content=body)
