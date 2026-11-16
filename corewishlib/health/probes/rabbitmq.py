"""
RabbitMQ health probe — verifies the broker connection is open.
"""

from __future__ import annotations

import asyncio

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class RabbitMQProbe(TimedProbe):
    """Checks a Pika connection is open and not closed.

    ``connection_factory`` is called in a worker thread (it may open a
    blocking connection), so it never stalls the event loop.
    """

    name = "rabbitmq"

    def __init__(self, connection_factory, probe_name: str = "rabbitmq") -> None:
        self._factory = connection_factory
        self.name = probe_name

    def _is_open(self) -> bool:
        conn = self._factory()
        return bool(conn and conn.is_open)

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                if await asyncio.to_thread(self._is_open):
                    return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message="Connection is not open")
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
