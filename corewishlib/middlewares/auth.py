"""
API Key Authentication Middleware.
Supports header-based, Bearer token, and query parameter API key extraction.
"""

import hmac

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from typing import List, Callable, Optional, Set
from datetime import datetime, timezone



class AuthMiddleware(BaseHTTPMiddleware):
    """
    API key authentication middleware.

    Args:
        app: ASGI application.
        api_keys: List of valid API keys.
        exempt_paths: Paths that skip auth (supports trailing * wildcard).
        header_name: Header name for the API key.
        custom_auth_func: Optional async callable(api_key, request) -> bool.
    """

    def __init__(self, app, api_keys: List[str] = None, exempt_paths: List[str] = None,
                 header_name: str = "X-API-Key", custom_auth_func: Optional[Callable] = None):
        super().__init__(app)
        self.api_keys: Set[str] = set(api_keys or [])
        self.exempt_paths = exempt_paths or ["/docs", "/redoc", "/openapi.json", "/health"]
        self.header_name = header_name
        self.custom_auth_func = custom_auth_func

    def _is_exempt(self, path: str) -> bool:
        for p in self.exempt_paths:
            if p.endswith("*"):
                if path.startswith(p[:-1]):
                    return True
            elif p == path:
                return True
        return False

    def _extract_key(self, request: Request) -> Optional[str]:
        key = request.headers.get(self.header_name)
        if key:
            return key
        auth = request.headers.get("Authorization")
        if auth and auth.startswith("Bearer "):
            return auth[7:]
        # Query-string keys end up in access logs and browser history; kept
        # for clients that cannot set headers (e.g. plain links, websockets).
        return request.query_params.get("api_key")

    async def dispatch(self, request: Request, call_next):
        if self._is_exempt(request.url.path):
            return await call_next(request)

        api_key = self._extract_key(request)
        if not api_key:
            return self._error(request, "API key is required")

        is_valid = False
        if self.custom_auth_func:
            try:
                is_valid = await self.custom_auth_func(api_key, request)
            except Exception:
                is_valid = False
        else:
            # Constant-time comparison: response timing must not reveal how
            # much of a guessed key was correct.
            candidate = api_key.encode("utf-8")
            is_valid = any(hmac.compare_digest(candidate, key.encode("utf-8")) for key in self.api_keys)

        if not is_valid:
            return self._error(request, "Invalid API key")

        request.state.authenticated = True
        request.state.api_key = api_key
        return await call_next(request)

    def _error(self, request: Request, detail: str) -> JSONResponse:
        return JSONResponse(status_code=401, content={
            "success": False, "error_code": 401, "message": "Authentication failed",
            "detail": detail, "path": request.url.path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
