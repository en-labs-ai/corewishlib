"""
Redis health probe — calls PING and measures latency.
"""

from __future__ import annotations

import inspect

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class RedisProbe(TimedProbe):
    """Checks Redis connectivity. Accepts sync or async Redis client."""

    name = "redis"

    def __init__(self, client, probe_name: str = "redis") -> None:
        self._client = client
        self.name = probe_name

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                # redis.asyncio's ping() is a plain method returning an awaitable,
                # so inspect the *result* rather than the function.
                result = self._client.ping()
                if inspect.isawaitable(result):
                    result = await result
                if result:
                    return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message="PING returned False")
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
