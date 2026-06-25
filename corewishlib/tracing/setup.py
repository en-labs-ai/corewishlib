"""
setup_tracing() — bootstrap OpenTelemetry once at application startup.
Call this before the first request is handled.
"""

from __future__ import annotations

from loguru import logger

from corewishlib.tracing.config import TracingConfig


def setup_tracing(config: TracingConfig) -> None:
    """
    Initialise the global OpenTelemetry TracerProvider.
    Falls back gracefully if opentelemetry packages are not installed.

    Args:
        config: TracingConfig instance.
    """
    if not config.enabled:
        logger.info("Tracing disabled by configuration")
        return

    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_VERSION, Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        resource = Resource.create({
            SERVICE_NAME: config.service_name,
            SERVICE_VERSION: config.service_version,
            **config.attributes,
        })

        provider = TracerProvider(resource=resource)

        if config.otlp_endpoint:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            exporter = OTLPSpanExporter(endpoint=config.otlp_endpoint)
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info(f"Tracing: OTLP exporter -> {config.otlp_endpoint}")
        else:
            logger.warning("Tracing: no OTLP endpoint configured — spans not exported")

        trace.set_tracer_provider(provider)
        logger.info(f"Tracing: initialised for service '{config.service_name}'")

    except ImportError:
        logger.warning(
            "Tracing: opentelemetry packages not installed. "
            "Install with: pip install corewishlib[tracing]"
        )


def get_tracer(name: str = "corewishlib"):
    """Return the global tracer. Returns a no-op tracer if OTel is not installed."""
    try:
        from opentelemetry import trace
        return trace.get_tracer(name)
    except ImportError:
        return _NoOpTracer()


class _NoOpTracer:
    """Silent no-op tracer used when opentelemetry is not installed."""
    def start_as_current_span(self, name, **_):
        from contextlib import contextmanager
        @contextmanager
        def _ctx():
            yield None
        return _ctx()
