"""
ServiceConfig — a single declarative description of a microservice deployment.
This is the input model for all Kubernetes and Helm generators.
Everything a generator needs lives here — no scattered kwargs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ResourceRequirements:
    cpu_request: str = "100m"
    cpu_limit: str = "500m"
    memory_request: str = "128Mi"
    memory_limit: str = "512Mi"


@dataclass
class ProbeConfig:
    """Liveness / readiness probe configuration."""
    path: str = "/health"
    port: int = 8080
    initial_delay_seconds: int = 15
    period_seconds: int = 10
    failure_threshold: int = 3


@dataclass
class HPAConfig:
    """Horizontal Pod Autoscaler configuration."""
    enabled: bool = True
    min_replicas: int = 2
    max_replicas: int = 10
    cpu_utilization_target: int = 70


@dataclass
class IngressConfig:
    enabled: bool = False
    host: str = ""
    path: str = "/"
    tls_enabled: bool = False
    tls_secret_name: str = ""
    annotations: Dict[str, str] = field(default_factory=dict)


@dataclass
class ServiceConfig:
    """
    Complete description of a backend microservice deployment.

    Example::

        config = ServiceConfig(
            name="user-service",
            image="my-registry/user-service",
            tag="1.0.0",
            port=8080,
            replicas=2,
            env={"DATABASE_URL": "postgresql://...", "LOG_LEVEL": "INFO"},
            ingress=IngressConfig(enabled=True, host="api.example.com"),
        )
    """

    name: str
    image: str
    tag: str = "latest"
    port: int = 8080
    replicas: int = 2
    namespace: str = "default"

    env: Dict[str, str] = field(default_factory=dict)
    secret_env: List[str] = field(default_factory=list)  # keys loaded from K8s secret
    config_map_name: Optional[str] = None

    resources: ResourceRequirements = field(default_factory=ResourceRequirements)
    liveness_probe: ProbeConfig = field(default_factory=ProbeConfig)
    readiness_probe: ProbeConfig = field(default_factory=lambda: ProbeConfig(initial_delay_seconds=5))

    hpa: HPAConfig = field(default_factory=HPAConfig)
    ingress: IngressConfig = field(default_factory=IngressConfig)

    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)

    service_type: str = "ClusterIP"  # ClusterIP | NodePort | LoadBalancer
    service_account: Optional[str] = None

    @property
    def full_image(self) -> str:
        return f"{self.image}:{self.tag}"

    @property
    def selector_labels(self) -> Dict[str, str]:
        """Stable labels used by selectors. A Deployment selector is immutable,
        so it must never contain the image tag (that would break every upgrade)."""
        return {"app": self.name}

    @property
    def pod_labels(self) -> Dict[str, str]:
        """Labels stamped on pods: selector labels plus the deployed version."""
        return {**self.selector_labels, "version": self.tag, **self.labels}
