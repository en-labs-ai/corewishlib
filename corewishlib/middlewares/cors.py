"""
CORS (Cross-Origin Resource Sharing) Middleware.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from typing import List


class CORSMiddleware(BaseHTTPMiddleware):
    """Middleware that adds CORS headers to responses."""

    def __init__(self, app, allow_origins: List[str] = None, allow_methods: List[str] = None,
                 allow_headers: List[str] = None, allow_credentials: bool = False,
                 expose_headers: List[str] = None, max_age: int = 600):
        super().__init__(app)
        self.allow_origins = allow_origins or ["*"]
        self.allow_methods = allow_methods or ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"]
        self.allow_headers = allow_headers or ["*"]
        self.allow_credentials = allow_credentials
        self.expose_headers = expose_headers or []
        self.max_age = max_age

    async def dispatch(self, request, call_next):
        origin = request.headers.get("origin")
        if request.method == "OPTIONS":
            response = Response()
            return self._add_headers(response, origin)
        response = await call_next(request)
        return self._add_headers(response, origin)

    def _add_headers(self, response: Response, origin: str = None) -> Response:
        if "*" in self.allow_origins or (origin and origin in self.allow_origins):
            response.headers["Access-Control-Allow-Origin"] = origin or "*"
        elif self.allow_origins:
            response.headers["Access-Control-Allow-Origin"] = self.allow_origins[0]

        response.headers["Access-Control-Allow-Methods"] = ", ".join(self.allow_methods)
        response.headers["Access-Control-Allow-Headers"] = ", ".join(self.allow_headers)
        if self.allow_credentials:
            response.headers["Access-Control-Allow-Credentials"] = "true"
        if self.expose_headers:
            response.headers["Access-Control-Expose-Headers"] = ", ".join(self.expose_headers)
        response.headers["Access-Control-Max-Age"] = str(self.max_age)
        return response
