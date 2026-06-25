"""
Kubernetes manifest generator.
Each method produces a standalone YAML-serialisable dict.
Single Responsibility: one method per resource type.
"""

from __future__ import annotations

from typing import Any, Dict, List

from corewishlib.kubernetes.models import ServiceConfig


class ManifestGenerator:
    """
    Generates Kubernetes resource dicts from a ServiceConfig.
    All outputs are plain dicts — serialize with PyYAML or your own formatter.

    Example::

        gen = ManifestGenerator(config)
        manifests = gen.all()
        for name, doc in manifests.items():
            with open(f"{name}.yaml", "w") as f:
                yaml.dump(doc, f)
    """

    def __init__(self, config: ServiceConfig) -> None:
        self._c = config

    def deployment(self) -> Dict[str, Any]:
        c = self._c
        container: Dict[str, Any] = {
            "name": c.name,
            "image": c.full_image,
            "imagePullPolicy": "Always",
            "ports": [{"containerPort": c.port, "protocol": "TCP"}],
            "resources": {
                "requests": {"cpu": c.resources.cpu_request, "memory": c.resources.memory_request},
                "limits": {"cpu": c.resources.cpu_limit, "memory": c.resources.memory_limit},
            },
            "livenessProbe": self._http_probe(c.liveness_probe),
            "readinessProbe": self._http_probe(c.readiness_probe),
        }

        if c.env:
            container["env"] = [{"name": k, "value": v} for k, v in c.env.items()]

        if c.secret_env:
            secret_refs = [
                {"name": k, "valueFrom": {"secretKeyRef": {"name": f"{c.name}-secret", "key": k}}}
                for k in c.secret_env
            ]
            container.setdefault("env", [])
            container["env"] += secret_refs

        if c.config_map_name:
            container["envFrom"] = [{"configMapRef": {"name": c.config_map_name}}]

        pod_spec: Dict[str, Any] = {"containers": [container]}
        if c.service_account:
            pod_spec["serviceAccountName"] = c.service_account

        return {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": self._metadata(),
            "spec": {
                "replicas": c.replicas,
                "selector": {"matchLabels": c.selector_labels},
                "template": {
                    "metadata": {"labels": {**c.selector_labels, **c.labels}},
                    "spec": pod_spec,
                },
                "strategy": {"type": "RollingUpdate", "rollingUpdate": {"maxSurge": 1, "maxUnavailable": 0}},
            },
        }

    def service(self) -> Dict[str, Any]:
        c = self._c
        return {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": self._metadata(),
            "spec": {
                "type": c.service_type,
                "selector": c.selector_labels,
                "ports": [{"port": c.port, "targetPort": c.port, "protocol": "TCP", "name": "http"}],
            },
        }

    def hpa(self) -> Dict[str, Any]:
        c = self._c
        return {
            "apiVersion": "autoscaling/v2",
            "kind": "HorizontalPodAutoscaler",
            "metadata": self._metadata(),
            "spec": {
                "scaleTargetRef": {"apiVersion": "apps/v1", "kind": "Deployment", "name": c.name},
                "minReplicas": c.hpa.min_replicas,
                "maxReplicas": c.hpa.max_replicas,
                "metrics": [{
                    "type": "Resource",
                    "resource": {
                        "name": "cpu",
                        "target": {"type": "Utilization", "averageUtilization": c.hpa.cpu_utilization_target},
                    },
                }],
            },
        }

    def ingress(self) -> Dict[str, Any]:
        c = self._c
        ing: Dict[str, Any] = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {**self._metadata(), "annotations": c.ingress.annotations},
            "spec": {
                "rules": [{
                    "host": c.ingress.host,
                    "http": {"paths": [{
                        "path": c.ingress.path,
                        "pathType": "Prefix",
                        "backend": {"service": {"name": c.name, "port": {"number": c.port}}},
                    }]},
                }]
            },
        }
        if c.ingress.tls_enabled:
            ing["spec"]["tls"] = [{"hosts": [c.ingress.host], "secretName": c.ingress.tls_secret_name}]
        return ing

    def configmap(self, data: Dict[str, str]) -> Dict[str, Any]:
        return {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": self._metadata(name=self._c.config_map_name or f"{self._c.name}-config"),
            "data": data,
        }

    def all(self) -> Dict[str, Dict[str, Any]]:
        """Return all applicable manifests keyed by resource filename."""
        c = self._c
        result = {
            "deployment": self.deployment(),
            "service": self.service(),
        }
        if c.hpa.enabled:
            result["hpa"] = self.hpa()
        if c.ingress.enabled:
            result["ingress"] = self.ingress()
        return result

    def _metadata(self, name: str = None) -> Dict[str, Any]:
        c = self._c
        meta: Dict[str, Any] = {
            "name": name or c.name,
            "namespace": c.namespace,
            "labels": {**c.selector_labels, **c.labels},
        }
        if c.annotations:
            meta["annotations"] = c.annotations
        return meta

    @staticmethod
    def _http_probe(probe) -> Dict[str, Any]:
        return {
            "httpGet": {"path": probe.path, "port": probe.port},
            "initialDelaySeconds": probe.initial_delay_seconds,
            "periodSeconds": probe.period_seconds,
            "failureThreshold": probe.failure_threshold,
        }
