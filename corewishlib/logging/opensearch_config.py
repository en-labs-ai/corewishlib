"""
OpenSearch Logging Configuration.
"""

import socket
from dataclasses import dataclass, field


@dataclass
class OpenSearchConfig:
    """
    Configuration for the OpenSearch log handler.

    Usage:
        config = OpenSearchConfig(
            opensearch_url="https://my-opensearch:9200",
            username="admin",
            password="secret",
            base_index_name="my-app-logs",
        )
    """

    opensearch_url: str = "https://localhost:9200"
    username: str = "admin"
    password: str = "admin"
    base_index_name: str = "app-logs"
    include_hostname: bool = True
    enabled: bool = True
    batch_size: int = 100
    flush_interval: int = 5
    max_retries: int = 3
    timeout: int = 10
    log_retention_days: int = 7
    index_rollover_size: str = "10gb"
    index_rollover_age: str = "1d"
    application_name: str = "app"
    verify_ssl: bool = False

    def get_index_name(self) -> str:
        """Build the full index name, optionally including hostname."""
        if self.include_hostname:
            hostname = socket.gethostname().lower().replace(".", "-").replace("_", "-")
            return f"{self.base_index_name}-{hostname}"
        return self.base_index_name
