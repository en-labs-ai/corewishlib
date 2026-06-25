"""
TracingMiddleware — injects trace context into every incoming HTTP request.
Adds trace_id to response headers for client-side correlation.

Requires ``starlette`` (installed via ``corewishlib[fastapi]``).
"""

from __future__ import annotations

from corewishlib.tracing.setup import get_tracer

try:
    from starlette.middleware.base import BaseHTTPMiddleware
    from starlette.requests import Request
    _starlette_available = True
except ImportError:
    BaseHTTPMiddleware = object  # type: ignore[assignment,misc]
    Request = None  # type: ignore[assignment]
    _starlette_available = False


class TracingMiddleware(BaseHTTPMiddleware):
    """
    FastAPI/Starlette middleware that creates a root span per request
    and propagates trace context from incoming headers.

    Args:
        app: ASGI application.
        tracer_name: Tracer identity (matches setup_tracing service name).
        inject_header: Add X-Trace-Id response header if True.
    """

    def __init__(self, app, tracer_name: str = "corewishlib", inject_header: bool = True) -> None:
        if not _starlette_available:
            raise ImportError(
                "TracingMiddleware requires starlette. "
                "Install with: pip install corewishlib[fastapi]"
            )
        super().__init__(app)
        self._tracer_name = tracer_name
        self._inject = inject_header

    async def dispatch(self, request: Request, call_next):
        span_name = f"{request.method} {request.url.path}"
        tracer = get_tracer(self._tracer_name)

        with tracer.start_as_current_span(span_name) as span:
            if span:
                span.set_attribute("http.method", request.method)
                span.set_attribute("http.url", str(request.url))
                span.set_attribute("http.route", request.url.path)

            response = await call_next(request)

            if span and self._inject:
                try:
                    from opentelemetry import trace as otel_trace
                    ctx = otel_trace.get_current_span().get_span_context()
                    if ctx.is_valid:
                        response.headers["X-Trace-Id"] = format(ctx.trace_id, "032x")
                except Exception:
                    pass

            if span:
                span.set_attribute("http.status_code", response.status_code)

            return response
