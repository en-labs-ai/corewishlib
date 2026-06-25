"""
HTTP health probe — checks an upstream service endpoint.
Useful for verifying third-party API availability.
"""

from __future__ import annotations

from corewishlib.health.probe import ProbeResult, ProbeStatus, TimedProbe


class HttpProbe(TimedProbe):
    """
    GETs *url* and expects status_code == *expected_status* (default 200).

    Args:
        name: Human-readable probe name.
        url: URL to check.
        expected_status: Expected HTTP status code.
        timeout: Request timeout in seconds.
    """

    def __init__(self, name: str, url: str, expected_status: int = 200, timeout: int = 5) -> None:
        self.name = name
        self._url = url
        self._expected = expected_status
        self._timeout = timeout

    async def check(self) -> ProbeResult:
        async def _inner():
            try:
                import httpx
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    r = await client.get(self._url)
                if r.status_code == self._expected:
                    return ProbeResult(
                        name=self.name, status=ProbeStatus.HEALTHY,
                        metadata={"status_code": r.status_code, "url": self._url},
                    )
                return ProbeResult(
                    name=self.name, status=ProbeStatus.DEGRADED,
                    message=f"Expected {self._expected}, got {r.status_code}",
                    metadata={"url": self._url},
                )
            except Exception as exc:
                return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

        return await self.timed_check(_inner)
