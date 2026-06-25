"""
HealthChecker — aggregates multiple probes and produces a single HealthReport.
Runs all probes concurrently for speed.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List

from loguru import logger

from corewishlib.health.probe import IHealthProbe, ProbeResult, ProbeStatus


@dataclass
class HealthReport:
    status: ProbeStatus
    probes: Dict[str, ProbeResult]
    checked_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def is_healthy(self) -> bool:
        return self.status == ProbeStatus.HEALTHY

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "checked_at": self.checked_at,
            "probes": {
                name: {
                    "status": r.status.value,
                    "message": r.message,
                    "latency_ms": r.latency_ms,
                    "metadata": r.metadata,
                }
                for name, r in self.probes.items()
            },
        }


class HealthChecker:
    """
    Runs all registered probes concurrently and returns a HealthReport.

    Overall status rules:
      - HEALTHY:   all probes healthy
      - DEGRADED:  at least one probe degraded, none unhealthy
      - UNHEALTHY: at least one probe unhealthy

    Example::

        checker = HealthChecker()
        checker.add(RedisProbe(redis_client))
        checker.add(DatabaseProbe(session_factory))

        report = await checker.check_all()
        # FastAPI route:
        return JSONResponse(report.to_dict(), status_code=200 if report.is_healthy else 503)
    """

    def __init__(self) -> None:
        self._probes: List[IHealthProbe] = []

    def add(self, probe: IHealthProbe) -> "HealthChecker":
        """Register a probe. Returns self for chaining."""
        self._probes.append(probe)
        return self

    async def check_all(self) -> HealthReport:
        if not self._probes:
            return HealthReport(status=ProbeStatus.HEALTHY, probes={})

        results: List[ProbeResult] = await asyncio.gather(
            *[self._safe_check(p) for p in self._probes]
        )

        probes_map = {r.name: r for r in results}
        overall = self._aggregate(results)
        return HealthReport(status=overall, probes=probes_map)

    async def _safe_check(self, probe: IHealthProbe) -> ProbeResult:
        try:
            return await probe.check()
        except Exception as exc:
            logger.error(f"HealthChecker: probe '{probe.name}' raised unexpectedly: {exc}")
            return ProbeResult(name=probe.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

    @staticmethod
    def _aggregate(results: List[ProbeResult]) -> ProbeStatus:
        statuses = {r.status for r in results}
        if ProbeStatus.UNHEALTHY in statuses:
            return ProbeStatus.UNHEALTHY
        if ProbeStatus.DEGRADED in statuses:
            return ProbeStatus.DEGRADED
        return ProbeStatus.HEALTHY
