"""
Redis health probe — calls PING and optionally measures latency.
"""

from __future__ import annotations

from corewishlib.health.probe import IHealthProbe, ProbeResult, ProbeStatus, TimedProbe


class RedisProbe(TimedProbe):
    """Checks Redis connectivity. Accepts sync or async Redis client."""

    name = "redis"

    def __init__(self, client, probe_name: str = "redis") -> None:
        self._client = client
        self.name = probe_name

    async def check(self) -> ProbeResult:
        import asyncio

        async def _inner():
            try:
                if asyncio.iscoroutinefunction(self._client.ping):
                    result = await self._client.ping()
                else:
                    result = self._client.ping()
                if result:
                    return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message="PING returned False")
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
