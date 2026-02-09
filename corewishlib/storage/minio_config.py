"""
MinIO configuration dataclass for async service.

Usage:
    config = MinioConfig(host="minio", port=9000, bucket_name="uploads")
"""

from dataclasses import dataclass


@dataclass
class MinioConfig:
    """Connection configuration for a MinIO / S3-compatible server."""

    host: str = "localhost"
    port: int = 9000
    access_key: str = "minioadmin"
    secret_key: str = "minioadmin"
    bucket_name: str = "default-bucket"
    secure: bool = False
    max_workers: int = 4

    @property
    def endpoint(self) -> str:
        return f"{self.host}:{self.port}"
