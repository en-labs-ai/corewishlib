"""
Health probe protocol and result model.
Every concrete probe implements IHealthProbe — nothing else is required.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Protocol, runtime_checkable


class ProbeStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclass
class ProbeResult:
    name: str
    status: ProbeStatus
    message: Optional[str] = None
    latency_ms: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_healthy(self) -> bool:
        return self.status == ProbeStatus.HEALTHY


@runtime_checkable
class IHealthProbe(Protocol):
    """Every health probe implements exactly this one method."""
    name: str

    async def check(self) -> ProbeResult: ...


class TimedProbe:
    """Mixin that measures latency of the inner check automatically."""

    async def timed_check(self, inner_check) -> ProbeResult:
        start = time.perf_counter()
        result: ProbeResult = await inner_check()
        result.latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return result
