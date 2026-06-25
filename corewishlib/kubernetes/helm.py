"""
HelmChartGenerator — produces a complete Helm chart directory structure.

Output layout:
  <name>/
    Chart.yaml
    values.yaml
    templates/
      deployment.yaml
      service.yaml
      hpa.yaml
      ingress.yaml
      _helpers.tpl
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from loguru import logger

from corewishlib.kubernetes.manifests import ManifestGenerator
from corewishlib.kubernetes.models import ServiceConfig


class HelmChartGenerator:
    """
    Generates a production-ready Helm chart from a ServiceConfig.

    Example::

        gen = HelmChartGenerator(config)
        gen.generate(output_dir="./charts")
        # Creates ./charts/user-service/Chart.yaml, values.yaml, templates/...
    """

    def __init__(self, config: ServiceConfig) -> None:
        self._config = config
        self._manifests = ManifestGenerator(config)

    def generate(self, output_dir: str = ".") -> Path:
        """Write the full chart to *output_dir/<service-name>/*. Returns chart root path."""
        try:
            import yaml
        except ImportError:
            raise ImportError("PyYAML is required. Install with: pip install pyyaml")

        c = self._config
        chart_root = Path(output_dir) / c.name
        templates_dir = chart_root / "templates"
        templates_dir.mkdir(parents=True, exist_ok=True)

        (chart_root / "Chart.yaml").write_text(yaml.dump(self._chart_yaml(), sort_keys=False))
        (chart_root / "values.yaml").write_text(yaml.dump(self._values_yaml(), sort_keys=False))
        (templates_dir / "_helpers.tpl").write_text(self._helpers_tpl())

        for name, doc in self._manifests.all().items():
            (templates_dir / f"{name}.yaml").write_text(yaml.dump(doc, sort_keys=False))

        logger.info(f"Helm chart generated at: {chart_root}")
        return chart_root

    def _chart_yaml(self) -> Dict[str, Any]:
        c = self._config
        return {
            "apiVersion": "v2",
            "name": c.name,
            "description": f"Helm chart for {c.name}",
            "type": "application",
            "version": "0.1.0",
            "appVersion": c.tag,
        }

    def _values_yaml(self) -> Dict[str, Any]:
        c = self._config
        return {
            "replicaCount": c.replicas,
            "image": {"repository": c.image, "tag": c.tag, "pullPolicy": "Always"},
            "service": {"type": c.service_type, "port": c.port},
            "resources": {
                "requests": {"cpu": c.resources.cpu_request, "memory": c.resources.memory_request},
                "limits": {"cpu": c.resources.cpu_limit, "memory": c.resources.memory_limit},
            },
            "autoscaling": {
                "enabled": c.hpa.enabled,
                "minReplicas": c.hpa.min_replicas,
                "maxReplicas": c.hpa.max_replicas,
                "targetCPUUtilizationPercentage": c.hpa.cpu_utilization_target,
            },
            "ingress": {
                "enabled": c.ingress.enabled,
                "host": c.ingress.host,
                "path": c.ingress.path,
                "tls": c.ingress.tls_enabled,
            },
            "env": c.env,
            "namespace": c.namespace,
        }

    @staticmethod
    def _helpers_tpl() -> str:
        return """\
{{/*
Common labels
*/}}
{{- define "service.labels" -}}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}
"""
