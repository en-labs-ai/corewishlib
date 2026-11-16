"""
Response Compression Middleware.
Supports gzip and brotli compression with configurable thresholds.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from gzip import compress
from typing import List


class CompressionMiddleware(BaseHTTPMiddleware):
    """Middleware that compresses responses using gzip or brotli."""

    def __init__(self, app, minimum_size: int = 500, compression_level: int = 6,
                 excluded_paths: List[str] = None, excluded_media_types: List[str] = None):
        super().__init__(app)
        self.minimum_size = minimum_size
        self.compression_level = compression_level
        self.excluded_paths = excluded_paths or []
        self.excluded_media_types = excluded_media_types or [
            "image/", "video/", "audio/", "application/zip", "application/gzip", "application/pdf",
        ]

    def _should_compress(self, request: Request, response: Response) -> bool:
        # A body iterator without content-length means a true streaming response —
        # don't buffer those. (call_next always returns an iterator-based response,
        # but buffered ones carry content-length.)
        if getattr(response, "body_iterator", None) is not None and not response.headers.get("content-length"):
            return False
        if any(p in request.url.path for p in self.excluded_paths):
            return False
        ct = response.headers.get("content-type", "")
        if any(m in ct for m in self.excluded_media_types):
            return False
        if response.headers.get("content-encoding"):
            return False
        cl = response.headers.get("content-length")
        if cl and int(cl) < self.minimum_size:
            return False
        return True

    def _accepted(self, request: Request) -> List[str]:
        ae = request.headers.get("accept-encoding", "")
        encs = []
        for e in ae.split(","):
            e = e.strip().lower()
            if e.startswith("br"):
                encs.append("br")
            elif e.startswith("gzip"):
                encs.append("gzip")
        return encs

    def _compress(self, content: bytes, encoding: str) -> bytes:
        if encoding == "br":
            try:
                from brotli import compress as brotli_compress
                return brotli_compress(content, quality=self.compression_level)
            except ImportError:
                return compress(content, compresslevel=self.compression_level)
        return compress(content, compresslevel=self.compression_level)

    async def _read_body(self, response: Response) -> bytes:
        body_iterator = getattr(response, "body_iterator", None)
        if body_iterator is not None:
            chunks = []
            async for chunk in body_iterator:
                chunks.append(chunk.encode("utf-8") if isinstance(chunk, str) else chunk)
            return b"".join(chunks)
        return response.body

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if not self._should_compress(request, response):
            return response

        accepted = self._accepted(request)
        encoding = "br" if "br" in accepted else "gzip" if "gzip" in accepted else None
        if not encoding:
            return response

        # Reading the body consumes the response stream, so from here on we
        # must always answer with a freshly built response.
        content = await self._read_body(response)
        passthrough = Response(
            content=content, status_code=response.status_code,
            headers=dict(response.headers), media_type=response.headers.get("content-type"),
        )
        try:
            if len(content) < self.minimum_size:
                return passthrough

            compressed = self._compress(content, encoding)
            if len(compressed) >= len(content) * 0.9:
                return passthrough

            new_resp = Response(
                content=compressed, status_code=response.status_code,
                headers=dict(response.headers), media_type=response.headers.get("content-type"),
            )
            new_resp.headers["content-encoding"] = encoding
            # Tell caches the body depends on the request's Accept-Encoding.
            new_resp.headers.add_vary_header("Accept-Encoding")
            new_resp.headers["content-length"] = str(len(compressed))
            return new_resp
        except Exception:
            return passthrough
