"""
Async-friendly MinIO (S3-compatible) Storage Service.
All heavy I/O runs in a thread pool so it won't block the event loop.

Usage:
    service = MinioService(MinioConfig(host="minio", bucket_name="uploads"))
    object_name = await service.upload_file(data, folder="avatars")
    data = await service.download_file(object_name)
"""

import io
import json
import uuid
import asyncio
import mimetypes
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List

from loguru import logger
from minio import Minio
from minio.error import S3Error

from .minio_config import MinioConfig


class MinioService:
    """Async-friendly MinIO storage service."""

    def __init__(self, config: MinioConfig):
        self.config = config
        self.bucket_name = config.bucket_name
        self.client: Optional[Minio] = None
        self._thread_pool = ThreadPoolExecutor(max_workers=config.max_workers)
        self._connect()

    def _connect(self):
        try:
            self.client = Minio(
                self.config.endpoint,
                access_key=self.config.access_key,
                secret_key=self.config.secret_key,
                secure=self.config.secure,
            )
            logger.info(f"Connected to MinIO at {self.config.endpoint}")
            self._ensure_bucket_exists()
        except Exception as e:
            logger.error(f"MinIO connection failed: {e}")
            self.client = None

    def _ensure_bucket_exists(self):
        if self.client is None:
            return
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Bucket created: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Bucket creation error: {e}")
            self.client = None

    def _check_client(self):
        if self.client is None:
            raise ConnectionError("MinIO client is not connected")

    async def _run_in_executor(self, func, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(
            self._thread_pool,
            lambda: func(*args, **kwargs),
        )

    async def upload_file(
        self, data: bytes, folder: str = "",
        filename: Optional[str] = None, content_type: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Upload bytes to MinIO. Returns the full object name."""
        self._check_client()

        if not filename:
            extension = mimetypes.guess_extension(content_type) if content_type else None
            filename = f"{uuid.uuid4().hex}{extension or '.bin'}"

        object_name = f"{folder}/{filename}" if folder else filename

        if not content_type:
            guessed, _ = mimetypes.guess_type(filename)
            content_type = guessed or "application/octet-stream"

        meta = {k: str(v) for k, v in (metadata or {}).items()}
        meta["upload_timestamp"] = datetime.now(timezone.utc).isoformat()

        await self._run_in_executor(
            self.client.put_object,
            self.bucket_name,
            object_name,
            io.BytesIO(data),
            len(data),
            content_type=content_type,
            metadata=meta,
        )
        logger.info(f"Uploaded: {object_name} ({len(data)} bytes)")
        return object_name

    async def upload_json(
        self,
        data: Any,
        folder: str = "",
        filename: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        ensure_ascii: bool = False,
        indent: Optional[int] = None,
    ) -> str:
        """Serialize a JSON payload and upload it as an object."""
        if filename is None:
            filename = f"{uuid.uuid4().hex}.json"

        payload = json.dumps(data, ensure_ascii=ensure_ascii, indent=indent).encode("utf-8")
        return await self.upload_file(
            data=payload,
            folder=folder,
            filename=filename,
            content_type="application/json",
            metadata=metadata,
        )

    async def download_file(self, object_name: str) -> bytes:
        """Download an object and return its bytes."""
        self._check_client()

        def _download():
            response = None
            try:
                response = self.client.get_object(self.bucket_name, object_name)
                return response.read()
            finally:
                if response:
                    response.close()
                    response.release_conn()

        data = await self._run_in_executor(_download)
        logger.info(f"Downloaded: {object_name} ({len(data)} bytes)")
        return data

    async def download_json(self, object_name: str, encoding: str = "utf-8") -> Any:
        """Download and deserialize a JSON object."""
        data = await self.download_file(object_name)
        return json.loads(data.decode(encoding))

    async def delete_file(self, object_name: str) -> None:
        self._check_client()
        await self._run_in_executor(self.client.remove_object, self.bucket_name, object_name)
        logger.info(f"Deleted: {object_name}")

    async def list_objects(self, prefix: str = "", recursive: bool = True) -> List[Dict[str, Any]]:
        self._check_client()

        def _list():
            result = []
            for obj in self.client.list_objects(self.bucket_name, prefix=prefix, recursive=recursive):
                result.append({
                    "name": obj.object_name,
                    "size": obj.size,
                    "last_modified": obj.last_modified.isoformat() if obj.last_modified else None,
                    "etag": obj.etag,
                })
            return result

        return await self._run_in_executor(_list)

    async def file_exists(self, object_name: str) -> bool:
        self._check_client()

        def _exists():
            try:
                self.client.stat_object(self.bucket_name, object_name)
                return True
            except S3Error:
                return False

        return await self._run_in_executor(_exists)

    async def get_presigned_url(self, object_name: str, expires: timedelta = timedelta(hours=1)) -> str:
        self._check_client()
        return await self._run_in_executor(
            self.client.presigned_get_object,
            self.bucket_name,
            object_name,
            expires=expires,
        )

    async def health_check(self) -> Dict[str, Any]:
        if self.client is None:
            return {"status": "unhealthy", "message": "Client not connected"}
        try:
            exists = await self._run_in_executor(self.client.bucket_exists, self.bucket_name)
            return {"status": "healthy" if exists else "unhealthy", "bucket": self.bucket_name}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}

    def close(self):
        if hasattr(self, "_thread_pool"):
            self._thread_pool.shutdown(wait=False)
