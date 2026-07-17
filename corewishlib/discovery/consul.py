"""
Service Discovery using Consul.
Provides service lookup and KV store access via the Consul HTTP API.

Usage:
    from corewishlib.discovery import ConsulService
    consul = ConsulService(host="consul-server", port=8500)
    services = consul.get_service_addresses("my-api")
"""

import random
from typing import List, Optional, Dict, Any

from loguru import logger

try:
    import consul
    CONSUL_AVAILABLE = True
except ImportError:
    CONSUL_AVAILABLE = False


class ConsulService:
    """Consul service discovery and KV store client."""

    def __init__(self, host: str = "localhost", port: int = 8500, token: Optional[str] = None):
        if not CONSUL_AVAILABLE:
            raise ImportError("python-consul is not installed. Install with: pip install corewishlib[consul]")
        self.client = consul.Consul(host=host, port=port, token=token)
        logger.info(f"Consul client connected to {host}:{port}")

    def get_service_addresses(self, service_name: str, passing: bool = True) -> List[str]:
        """Return list of 'host:port' for healthy instances of a service."""
        _, nodes = self.client.health.service(service_name, passing=passing)
        addresses = []
        for node in nodes:
            svc = node["Service"]
            addr = svc.get("Address") or node["Node"]["Address"]
            port = svc.get("Port", 80)
            addresses.append(f"{addr}:{port}")
        return addresses

    def get_random_address(self, service_name: str, passing: bool = True) -> Optional[str]:
        """Return a random healthy address for a service, or None."""
        addrs = self.get_service_addresses(service_name, passing=passing)
        return random.choice(addrs) if addrs else None

    def kv_get(self, key: str) -> Optional[str]:
        """Get a value from Consul KV store."""
        _, data = self.client.kv.get(key)
        if data and data.get("Value"):
            return data["Value"].decode("utf-8")
        return None

    def kv_put(self, key: str, value: str) -> bool:
        """Set a value in Consul KV store."""
        return self.client.kv.put(key, value)

    def kv_delete(self, key: str) -> bool:
        """Delete a key from Consul KV store."""
        return self.client.kv.delete(key)

    def register_service(self, name: str, service_id: str, address: str, port: int,
                         tags: List[str] = None, check: Dict[str, Any] = None) -> bool:
        """Register a service with Consul."""
        try:
            self.client.agent.service.register(
                name=name, service_id=service_id, address=address,
                port=port, tags=tags or [], check=check,
            )
            logger.info(f"Registered service '{name}' ({service_id}) at {address}:{port}")
            return True
        except Exception as e:
            logger.error(f"Failed to register service '{name}': {e}")
            return False

    def deregister_service(self, service_id: str) -> bool:
        """Deregister a service from Consul."""
        try:
            self.client.agent.service.deregister(service_id)
            logger.info(f"Deregistered service '{service_id}'")
            return True
        except Exception as e:
            logger.error(f"Failed to deregister '{service_id}': {e}")
            return False
