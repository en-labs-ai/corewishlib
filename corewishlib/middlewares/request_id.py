"""
Request ID (correlation ID) Middleware.

Ensures every request carries a unique ID for log correlation and
distributed debugging:

- reuses the incoming ``X-Request-ID`` header when present and well-formed
  (so IDs propagate across services), otherwise generates a new UUID4
- stores the ID on ``request.state.request_id`` for handlers
- exposes the ID via the ``get_request_id()`` context helper, usable
  anywhere in the call stack (loggers, services, repositories)
- echoes the ID back on the response header

Usage:
    app.add_middleware(RequestIDMiddleware)

    from corewishlib.middlewares import get_request_id
    logger.info(f"[{get_request_id()}] processing order")
"""

import re
import uuid
from contextvars import ContextVar
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

_request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)

# Client-supplied IDs end up in logs and response headers, so only accept a
# conservative token shape (blocks log/header injection and oversized values).
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:\-]{1,128}$")


def get_request_id() -> Optional[str]:
    """Return the current request's ID, or None outside a request context."""
    return _request_id_var.get()


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Attach a correlation ID to every request/response.

    Args:
        app: ASGI application.
        header_name: Header used to read/propagate the ID (default: X-Request-ID).
    """

    def __init__(self, app, header_name: str = "X-Request-ID"):
        super().__init__(app)
        self.header_name = header_name

    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get(self.header_name)
        request_id = incoming if incoming and _SAFE_REQUEST_ID.match(incoming) else str(uuid.uuid4())
        request.state.request_id = request_id
        token = _request_id_var.set(request_id)
        try:
            response = await call_next(request)
        finally:
            _request_id_var.reset(token)
        response.headers[self.header_name] = request_id
        return response
