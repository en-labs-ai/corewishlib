"""
Security Headers Middleware.

Adds the baseline response headers recommended for JSON APIs (the OWASP
"secure headers" set). Each header is only added when the response does not
already define it, so individual routes can still override a value.

Usage:
    app.add_middleware(SecurityHeadersMiddleware)                 # sensible defaults
    app.add_middleware(SecurityHeadersMiddleware, hsts=True)      # behind HTTPS only
    MiddlewareStack.apply(app, security_headers=True)
"""

from typing import Dict, Optional

from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Args:
        app: ASGI application.
        hsts: Send ``Strict-Transport-Security``. Enable only when the service
            is always reached over HTTPS (browsers will refuse plain HTTP
            afterwards for ``hsts_max_age`` seconds).
        hsts_max_age: HSTS lifetime in seconds (default: one year).
        content_security_policy: Value for ``Content-Security-Policy``, or
            ``None`` to leave it unset. No default is applied because a strict
            policy would break the Swagger UI served at ``/docs``.
        extra_headers: Additional ``{header: value}`` pairs to add.
    """

    def __init__(
        self,
        app,
        hsts: bool = False,
        hsts_max_age: int = 31536000,
        content_security_policy: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ):
        super().__init__(app)
        self.headers: Dict[str, str] = {
            # Never let browsers guess (sniff) a different content type.
            "X-Content-Type-Options": "nosniff",
            # Forbid rendering responses inside frames (clickjacking).
            "X-Frame-Options": "DENY",
            # Do not leak URLs (which may contain ids/tokens) to other origins.
            "Referrer-Policy": "no-referrer",
            # Keep other origins from embedding/reading these responses.
            "Cross-Origin-Resource-Policy": "same-origin",
        }
        if hsts:
            self.headers["Strict-Transport-Security"] = f"max-age={hsts_max_age}; includeSubDomains"
        if content_security_policy:
            self.headers["Content-Security-Policy"] = content_security_policy
        self.headers.update(extra_headers or {})

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        for name, value in self.headers.items():
            response.headers.setdefault(name, value)
        return response
