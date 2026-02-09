"""
Synchronous MinIO file operations service.

Usage:
    settings = MinioSyncSettings.from_dict(config["minio_settings"])
    service = MinioSyncService(settings)
    path = service.download_file("path/to/object.pdf", destination_folder="./downloads")
"""

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from minio import Minio, S3Error
from loguru import logger

from corewishlib.resilience.backoff import exponential_backoff


@dataclass
class MinioSyncSettings:
    """Connection parameters for MinIO / S3-compatible storage."""

    host: str = field(default="localhost")
    port: str = field(default="9000")
    access_key: str = field(default="")
    secret_key: str = field(default="")
    bucket_name: str = field(default="")
    secure: bool = field(default=False)

    @property
    def endpoint(self) -> str:
        return f"{self.host}:{self.port}"

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MinioSyncSettings":
        return cls(
            host=data.get("host", "localhost"),
            port=str(data.get("port", "9000")),
            access_key=data.get("access_key", data.get("accessKey", "")),
            secret_key=data.get("secret_key", data.get("secretKey", "")),
            bucket_name=data.get("bucket_name", data.get("bucketName", "")),
            secure=data.get("secure", False),
        )


def _initialize_minio_client(settings: MinioSyncSettings, max_retries: int = 3) -> Minio:
    retries = 0
    while retries <= max_retries:
        try:
            client = Minio(endpoint=settings.endpoint, access_key=settings.access_key,
                           secret_key=settings.secret_key, secure=settings.secure)
            logger.success("MinIO client initialized successfully")
            return client
        except S3Error as exc:
            retries += 1
            if retries > max_retries:
                raise
            exponential_backoff(retries, exc)
        except Exception as exc:
            retries += 1
            if retries > max_retries:
                raise
            exponential_backoff(retries, exc)


class MinioSyncService:
    """Synchronous MinIO file operations service."""

    def __init__(self, settings: MinioSyncSettings):
        self.settings = settings
        self.bucket_name = settings.bucket_name
        self.client = _initialize_minio_client(settings)

    def download_file(
        self, object_name: str, destination_path: Optional[str] = None,
        bucket_name: Optional[str] = None, destination_folder: str = "./downloads",
        overwrite: bool = False,
    ) -> Optional[str]:
        try:
            bucket = bucket_name or self.bucket_name
            if destination_path is None:
                filename = os.path.basename(object_name)
                os.makedirs(destination_folder, exist_ok=True)
                full_path = os.path.join(destination_folder, filename)
            else:
                os.makedirs(os.path.dirname(os.path.abspath(destination_path)), exist_ok=True)
                full_path = destination_path

            if os.path.exists(full_path) and not overwrite:
                return full_path

            self.client.fget_object(bucket, object_name, full_path)
            logger.info(f"Downloaded: {full_path}")
            return full_path
        except Exception as exc:
            logger.exception(f"Error downloading {object_name}: {exc}")
            return None

    def upload_file(
        self, local_path: str, object_name: Optional[str] = None,
        bucket_name: Optional[str] = None, content_type: str = "application/octet-stream",
    ) -> bool:
        try:
            bucket = bucket_name or self.bucket_name
            if object_name is None:
                object_name = os.path.basename(local_path)
            self.client.fput_object(bucket, object_name, local_path, content_type=content_type)
            logger.info(f"Uploaded {local_path} -> {bucket}/{object_name}")
            return True
        except Exception as exc:
            logger.exception(f"Upload error: {exc}")
            return False

    def object_exists(self, object_name: str, bucket_name: Optional[str] = None) -> bool:
        try:
            self.client.stat_object(bucket_name or self.bucket_name, object_name)
            return True
        except S3Error:
            return False

    def delete_object(self, object_name: str, bucket_name: Optional[str] = None) -> bool:
        try:
            self.client.remove_object(bucket_name or self.bucket_name, object_name)
            return True
        except S3Error as exc:
            logger.exception(f"Delete error: {exc}")
            return False

    def list_objects(self, prefix: str = "", bucket_name: Optional[str] = None, recursive: bool = True) -> List[str]:
        bucket = bucket_name or self.bucket_name
        return [obj.object_name for obj in self.client.list_objects(bucket, prefix=prefix, recursive=recursive)]

    def ensure_bucket(self, bucket_name: Optional[str] = None) -> None:
        bucket = bucket_name or self.bucket_name
        if not self.client.bucket_exists(bucket):
            self.client.make_bucket(bucket)
            logger.info(f"Bucket '{bucket}' created")
