"""
HelmChartGenerator — produces a complete, genuinely templated Helm chart.

Output layout:
  <name>/
    Chart.yaml
    values.yaml            <- every tunable from ServiceConfig lives here
    templates/
      _helpers.tpl         <- names and labels shared by all templates
      deployment.yaml
      service.yaml
      hpa.yaml             <- rendered only when autoscaling.enabled
      ingress.yaml         <- rendered only when ingress.enabled

The templates read everything from ``.Values``, so the chart is reusable
across environments without regenerating it::

    helm install user-service ./charts/user-service \\
        --namespace prod --set image.tag=1.4.2 --set replicaCount=4

Resources are created in the release namespace (``--namespace``), and their
name defaults to the chart name (override with ``fullnameOverride``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from loguru import logger

from corewishlib.kubernetes.models import ProbeConfig, ServiceConfig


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

    def generate(self, output_dir: str = ".", chart_version: str = "0.1.0") -> Path:
        """Write the full chart to *output_dir/<service-name>/*. Returns chart root path.

        Args:
            output_dir: Parent directory of the chart folder.
            chart_version: Version of the chart itself (SemVer); the application
                version (``appVersion``) is the ServiceConfig tag.
        """
        try:
            import yaml
        except ImportError as exc:
            raise ImportError("PyYAML is required. Install with: pip install corewishlib[kubernetes]") from exc

        chart_root = Path(output_dir) / self._config.name
        templates_dir = chart_root / "templates"
        templates_dir.mkdir(parents=True, exist_ok=True)

        files = {
            chart_root / "Chart.yaml": yaml.safe_dump(self._chart_yaml(chart_version), sort_keys=False),
            chart_root / "values.yaml": yaml.safe_dump(self._values_yaml(), sort_keys=False),
            templates_dir / "_helpers.tpl": _HELPERS_TPL,
            templates_dir / "deployment.yaml": _DEPLOYMENT_TPL,
            templates_dir / "service.yaml": _SERVICE_TPL,
            templates_dir / "hpa.yaml": _HPA_TPL,
            templates_dir / "ingress.yaml": _INGRESS_TPL,
        }
        for path, content in files.items():
            path.write_text(content, encoding="utf-8")

        logger.info(f"Helm chart generated at: {chart_root}")
        return chart_root

    def _chart_yaml(self, chart_version: str = "0.1.0") -> Dict[str, Any]:
        c = self._config
        return {
            "apiVersion": "v2",
            "name": c.name,
            "description": f"Helm chart for {c.name}",
            "type": "application",
            "version": chart_version,
            "appVersion": str(c.tag),
        }

    def _values_yaml(self) -> Dict[str, Any]:
        """Defaults for every value the templates read (override with -f / --set)."""
        c = self._config
        return {
            # Resource name; empty = the chart name.
            "fullnameOverride": "",
            "replicaCount": c.replicas,
            "image": {"repository": c.image, "tag": str(c.tag), "pullPolicy": "Always"},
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
                "tlsSecretName": c.ingress.tls_secret_name,
                "annotations": dict(c.ingress.annotations),
            },
            # Plain environment variables: {NAME: value}.
            "env": {k: str(v) for k, v in c.env.items()},
            # Variables read from a Kubernetes Secret (key == variable name).
            "secretEnv": list(c.secret_env),
            # Secret holding secretEnv keys; empty = "<fullname>-secret".
            "secretName": "",
            # Optional ConfigMap loaded as environment variables.
            "configMapName": c.config_map_name or "",
            "serviceAccountName": c.service_account or "",
            "livenessProbe": self._probe_values(c.liveness_probe),
            "readinessProbe": self._probe_values(c.readiness_probe),
            # Extra labels added to every resource and to the pods.
            "extraLabels": dict(c.labels),
            # Annotations added to every resource's metadata.
            "annotations": dict(c.annotations),
        }

    @staticmethod
    def _probe_values(probe: ProbeConfig) -> Dict[str, Any]:
        return {
            "path": probe.path,
            "port": probe.port,
            "initialDelaySeconds": probe.initial_delay_seconds,
            "periodSeconds": probe.period_seconds,
            "failureThreshold": probe.failure_threshold,
        }


# ---------------------------------------------------------------------------
# Chart templates (Go-template text, written verbatim)
# ---------------------------------------------------------------------------

_HELPERS_TPL = """\
{{/*
Name used for every resource. Defaults to the chart name.
*/}}
{{- define "service.fullname" -}}
{{- default .Chart.Name .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Selector labels. A Deployment selector is immutable, so these must stay
stable across upgrades — never put the image tag or chart version here.
*/}}
{{- define "service.selectorLabels" -}}
app: {{ include "service.fullname" . }}
{{- end }}

{{/*
Common labels for every resource's metadata.
*/}}
{{- define "service.labels" -}}
{{ include "service.selectorLabels" . }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.extraLabels }}
{{ toYaml . }}
{{- end }}
{{- end }}
"""

_DEPLOYMENT_TPL = """\
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "service.fullname" . }}
  namespace: {{ .Release.Namespace }}
  labels:
    {{- include "service.labels" . | nindent 4 }}
  {{- with .Values.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  {{- if not .Values.autoscaling.enabled }}
  # Left out when the HPA is enabled, so "helm upgrade" does not fight the autoscaler.
  replicas: {{ .Values.replicaCount }}
  {{- end }}
  selector:
    matchLabels:
      {{- include "service.selectorLabels" . | nindent 6 }}
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        {{- include "service.selectorLabels" . | nindent 8 }}
        version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
        {{- with .Values.extraLabels }}
        {{- toYaml . | nindent 8 }}
        {{- end }}
    spec:
      {{- with .Values.serviceAccountName }}
      serviceAccountName: {{ . }}
      {{- end }}
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - name: http
              containerPort: {{ .Values.service.port }}
              protocol: TCP
          {{- if or .Values.env .Values.secretEnv }}
          env:
            {{- range $name, $value := .Values.env }}
            - name: {{ $name }}
              value: {{ $value | quote }}
            {{- end }}
            {{- range .Values.secretEnv }}
            - name: {{ . }}
              valueFrom:
                secretKeyRef:
                  name: {{ $.Values.secretName | default (printf "%s-secret" (include "service.fullname" $)) }}
                  key: {{ . }}
            {{- end }}
          {{- end }}
          {{- with .Values.configMapName }}
          envFrom:
            - configMapRef:
                name: {{ . }}
          {{- end }}
          livenessProbe:
            httpGet:
              path: {{ .Values.livenessProbe.path }}
              port: {{ .Values.livenessProbe.port }}
            initialDelaySeconds: {{ .Values.livenessProbe.initialDelaySeconds }}
            periodSeconds: {{ .Values.livenessProbe.periodSeconds }}
            failureThreshold: {{ .Values.livenessProbe.failureThreshold }}
          readinessProbe:
            httpGet:
              path: {{ .Values.readinessProbe.path }}
              port: {{ .Values.readinessProbe.port }}
            initialDelaySeconds: {{ .Values.readinessProbe.initialDelaySeconds }}
            periodSeconds: {{ .Values.readinessProbe.periodSeconds }}
            failureThreshold: {{ .Values.readinessProbe.failureThreshold }}
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
"""

_SERVICE_TPL = """\
apiVersion: v1
kind: Service
metadata:
  name: {{ include "service.fullname" . }}
  namespace: {{ .Release.Namespace }}
  labels:
    {{- include "service.labels" . | nindent 4 }}
  {{- with .Values.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  type: {{ .Values.service.type }}
  selector:
    {{- include "service.selectorLabels" . | nindent 4 }}
  ports:
    - name: http
      port: {{ .Values.service.port }}
      targetPort: http
      protocol: TCP
"""

_HPA_TPL = """\
{{- if .Values.autoscaling.enabled }}
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {{ include "service.fullname" . }}
  namespace: {{ .Release.Namespace }}
  labels:
    {{- include "service.labels" . | nindent 4 }}
  {{- with .Values.annotations }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {{ include "service.fullname" . }}
  minReplicas: {{ .Values.autoscaling.minReplicas }}
  maxReplicas: {{ .Values.autoscaling.maxReplicas }}
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: {{ .Values.autoscaling.targetCPUUtilizationPercentage }}
{{- end }}
"""

_INGRESS_TPL = """\
{{- if .Values.ingress.enabled }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ include "service.fullname" . }}
  namespace: {{ .Release.Namespace }}
  labels:
    {{- include "service.labels" . | nindent 4 }}
  {{- with (merge (dict) .Values.ingress.annotations .Values.annotations) }}
  annotations:
    {{- toYaml . | nindent 4 }}
  {{- end }}
spec:
  {{- if .Values.ingress.tls }}
  tls:
    - hosts:
        - {{ .Values.ingress.host | quote }}
      secretName: {{ .Values.ingress.tlsSecretName | default (printf "%s-tls" (include "service.fullname" .)) }}
  {{- end }}
  rules:
    - host: {{ .Values.ingress.host | quote }}
      http:
        paths:
          - path: {{ .Values.ingress.path }}
            pathType: Prefix
            backend:
              service:
                name: {{ include "service.fullname" . }}
                port:
                  name: http
{{- end }}
"""
