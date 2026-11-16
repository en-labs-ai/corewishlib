"""
CORS (Cross-Origin Resource Sharing) Middleware.

A thin wrapper around Starlette's spec-compliant ``CORSMiddleware`` that keeps
corewishlib's permissive defaults (any origin, common methods, any header).
Starlette's implementation handles the cases a hand-rolled one gets wrong:
preflight detection, ``Vary: Origin``, rejecting disallowed origins, and
never answering credentialed requests with a literal ``*``.
"""

from typing import List, Optional

from starlette.middleware.cors import CORSMiddleware as _StarletteCORSMiddleware


class CORSMiddleware(_StarletteCORSMiddleware):
    """Adds CORS headers to responses and answers preflight requests.

    Args:
        app: ASGI application.
        allow_origins: Allowed origins (default: any — ``["*"]``).
        allow_methods: Allowed HTTP methods.
        allow_headers: Allowed request headers (default: any).
        allow_credentials: Allow cookies/Authorization on cross-origin requests.
            Prefer an explicit origin list when enabling this.
        expose_headers: Response headers browsers may read.
        max_age: Seconds a preflight response may be cached.
        allow_origin_regex: Regex alternative to ``allow_origins``.
    """

    def __init__(
        self,
        app,
        allow_origins: Optional[List[str]] = None,
        allow_methods: Optional[List[str]] = None,
        allow_headers: Optional[List[str]] = None,
        allow_credentials: bool = False,
        expose_headers: Optional[List[str]] = None,
        max_age: int = 600,
        allow_origin_regex: Optional[str] = None,
    ):
        super().__init__(
            app,
            allow_origins=allow_origins or ["*"],
            allow_methods=allow_methods or ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
            allow_headers=allow_headers or ["*"],
            allow_credentials=allow_credentials,
            allow_origin_regex=allow_origin_regex,
            expose_headers=expose_headers or [],
            max_age=max_age,
        )
