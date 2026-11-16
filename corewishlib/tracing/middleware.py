"""
TracingMiddleware — one server span per incoming HTTP request.

- continues the caller's trace when the request carries W3C ``traceparent``
  headers (so spans from several services join into one distributed trace)
- records the response status and marks 5xx / unhandled exceptions as errors
- adds the trace id to the response as ``X-Trace-Id`` for client-side correlation

Requires ``starlette`` (installed via ``corewishlib[fastapi]``). Without the
OpenTelemetry packages the middleware is a transparent no-op.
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
    FastAPI/Starlette middleware that creates a server span per request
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
        try:
            from opentelemetry import trace as otel_trace
            from opentelemetry.propagate import extract
        except ImportError:
            return await call_next(request)  # tracing not installed: do nothing

        tracer = get_tracer(self._tracer_name)
        with tracer.start_as_current_span(
            f"{request.method} {request.url.path}",
            context=extract(request.headers),  # join the caller's trace, if any
            kind=otel_trace.SpanKind.SERVER,
        ) as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.route", request.url.path)

            # An exception escaping call_next is recorded on the span (and the
            # span marked as failed) by start_as_current_span itself.
            response = await call_next(request)

            span.set_attribute("http.status_code", response.status_code)
            if response.status_code >= 500:
                span.set_status(otel_trace.Status(otel_trace.StatusCode.ERROR))

            ctx = span.get_span_context()
            if self._inject and ctx.is_valid:
                response.headers["X-Trace-Id"] = format(ctx.trace_id, "032x")
            return response
