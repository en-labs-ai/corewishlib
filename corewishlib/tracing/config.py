"""
TracingConfig — all OpenTelemetry bootstrap settings in one place.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class TracingConfig:
    """
    Configuration for distributed tracing via OpenTelemetry.

    Args:
        service_name: Logical name of this service (appears in traces).
        service_version: Deployed version string.
        otlp_endpoint: OTLP gRPC endpoint (e.g. "http://jaeger:4317").
        enabled: Set False to disable all tracing (e.g. in tests).
        attributes: Extra resource attributes added to every span.

    Example::

        config = TracingConfig(
            service_name="user-service",
            service_version="1.0.0",
            otlp_endpoint="http://jaeger:4317",
        )
    """

    service_name: str
    service_version: str = "1.0.0"
    otlp_endpoint: Optional[str] = None
    enabled: bool = True
    attributes: Dict[str, str] = field(default_factory=dict)
