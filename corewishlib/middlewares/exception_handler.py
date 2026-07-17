"""
Global Exception Handling Middleware.
Catches all exceptions and returns standardized JSON error responses.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from datetime import datetime, timezone
from typing import Any, Dict, Optional
import inspect
import traceback

from corewishlib.exceptions import CommonException


class ExceptionHandlerMiddleware(BaseHTTPMiddleware):
    """
    Global exception handler - catches everything, returns structured JSON.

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
            return self._response(exc.status_code, exc.detail, exc.detail, path)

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
                return self._response(code, msg, detail, path)

        return self._response(
            500, "Internal Server Error",
            str(exc) if self.debug else "An unexpected error occurred",
            path, tb=traceback.format_exc() if self.debug else None,
        )

    def _response(self, status: int, message: str, detail: str, path: str, tb: Optional[str] = None) -> JSONResponse:
        body: Dict[str, Any] = {
            "success": False, "error_code": status, "message": message,
            "detail": detail, "path": path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if tb:
            body["traceback"] = tb
        return JSONResponse(status_code=status, content=body)
