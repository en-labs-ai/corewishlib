"""
OpenSearch Log Handler for Loguru.
Batches log records and ships them to OpenSearch via the bulk API.
"""

import json
import logging
import socket
import threading
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

import requests
import urllib3
from loguru import logger

from .opensearch_config import OpenSearchConfig


class OpenSearchHandler:
    """
    Custom Loguru sink that forwards logs to OpenSearch in batches.

    Args:
        config: An OpenSearchConfig instance with connection details.
    """

    def __init__(self, config: OpenSearchConfig):
        self.config = config
        self.opensearch_url = config.opensearch_url.rstrip("/")
        self.index_name = config.get_index_name()
        self.auth = (config.username, config.password)
        if not config.verify_ssl:
            # Only silence the TLS warning when verification was explicitly turned off
            # (previously it was silenced for the whole process at import time).
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

        self._log_buffer: List[Dict[str, Any]] = []
        self._buffer_lock = threading.Lock()
        self._flush_thread = None
        self._stop_event = threading.Event()

        self._last_health_check = 0
        self._health_check_interval = 60
        self._is_healthy = False

        self.hostname = socket.gethostname()

        self._start_flush_thread()
        self._check_opensearch_health()

    def _start_flush_thread(self):
        if self._flush_thread is None or not self._flush_thread.is_alive():
            self._flush_thread = threading.Thread(target=self._flush_worker, daemon=True)
            self._flush_thread.start()

    def _flush_worker(self):
        while not self._stop_event.is_set():
            try:
                self._stop_event.wait(self.config.flush_interval)
                if not self._stop_event.is_set():
                    self.flush()
            except Exception as e:
                print(f"OpenSearch flush worker error: {e}")

    def _check_opensearch_health(self) -> bool:
        current_time = time.time()
        if current_time - self._last_health_check < self._health_check_interval:
            return self._is_healthy
        try:
            response = requests.get(
                f"{self.opensearch_url}/_cluster/health",
                auth=self.auth, timeout=self.config.timeout,
                verify=self.config.verify_ssl,
            )
            self._is_healthy = response.status_code == 200
        except Exception:
            self._is_healthy = False
        self._last_health_check = current_time
        return self._is_healthy

    def create_index_if_not_exists(self):
        """Create the OpenSearch index with mappings and lifecycle policy."""
        try:
            self._create_lifecycle_policy()
            self._create_index_template()

            response = requests.head(
                f"{self.opensearch_url}/{self.index_name}",
                auth=self.auth, timeout=self.config.timeout,
                verify=self.config.verify_ssl,
            )

            if response.status_code == 404:
                policy_id = f"{self.config.base_index_name}_policy"
                mapping = {
                    "mappings": {
                        "properties": {
                            "@timestamp": {"type": "date"},
                            "level": {"type": "keyword"},
                            "message": {"type": "text"},
                            "module": {"type": "keyword"},
                            "function": {"type": "keyword"},
                            "file": {"type": "keyword"},
                            "line": {"type": "integer"},
                            "process_id": {"type": "integer"},
                            "thread_id": {"type": "keyword"},
                            "hostname": {"type": "keyword"},
                            "application": {"type": "keyword"},
                            "extra": {"type": "object"},
                            "exception": {
                                "type": "object",
                                "properties": {
                                    "type": {"type": "keyword"},
                                    "value": {"type": "text"},
                                    "traceback": {"type": "text"},
                                },
                            },
                        }
                    },
                    "settings": {
                        "number_of_shards": 1,
                        "number_of_replicas": 0,
                        "index.refresh_interval": "30s",
                        "opendistro.index_state_management.policy_id": policy_id,
                    },
                }
                requests.put(
                    f"{self.opensearch_url}/{self.index_name}",
                    json=mapping, auth=self.auth,
                    timeout=self.config.timeout, verify=self.config.verify_ssl,
                )
        except Exception as e:
            print(f"Failed to create OpenSearch index: {e}")

    def _create_lifecycle_policy(self):
        try:
            policy_id = f"{self.config.base_index_name}_policy"
            policy = {
                "policy": {
                    "description": f"{self.config.application_name} logs lifecycle policy",
                    "default_state": "hot",
                    "states": [
                        {
                            "name": "hot",
                            "actions": [],
                            "transitions": [{
                                "state_name": "delete",
                                "conditions": {"min_index_age": f"{self.config.log_retention_days}d"},
                            }],
                        },
                        {"name": "delete", "actions": [{"delete": {}}]},
                    ],
                    "ism_template": {
                        "index_patterns": [f"{self.config.base_index_name}-*"],
                        "priority": 100,
                    },
                }
            }
            requests.put(
                f"{self.opensearch_url}/_plugins/_ism/policies/{policy_id}",
                json=policy, auth=self.auth,
                timeout=self.config.timeout, verify=self.config.verify_ssl,
            )
        except Exception as e:
            print(f"Failed to create lifecycle policy: {e}")

    def _create_index_template(self):
        try:
            template_name = f"{self.config.base_index_name}_template"
            policy_id = f"{self.config.base_index_name}_policy"
            template = {
                "index_patterns": [f"{self.config.base_index_name}-*"],
                "template": {
                    "settings": {
                        "number_of_shards": 1,
                        "number_of_replicas": 0,
                        "index.refresh_interval": "30s",
                        "opendistro.index_state_management.policy_id": policy_id,
                    }
                },
                "priority": 200,
                "version": 1,
            }
            requests.put(
                f"{self.opensearch_url}/_index_template/{template_name}",
                json=template, auth=self.auth,
                timeout=self.config.timeout, verify=self.config.verify_ssl,
            )
        except Exception as e:
            print(f"Failed to create index template: {e}")

    def _format_log_record(self, record) -> Dict[str, Any]:
        """Convert a Loguru record into an OpenSearch document."""
        try:
            rec = record.record if hasattr(record, "record") else record

            def _get(obj, attr, default=None):
                val = getattr(obj, attr, None) or (obj.get(attr) if hasattr(obj, "get") else None)
                return val if val is not None else default

            ts = _get(rec, "time")
            ts_str = ts.isoformat() if hasattr(ts, "isoformat") else datetime.now(timezone.utc).isoformat()

            level = _get(rec, "level", {})
            level_name = getattr(level, "name", None) or (level.get("name") if isinstance(level, dict) else "INFO")

            file_info = _get(rec, "file", {})
            file_name = getattr(file_info, "name", None) or (file_info.get("name") if isinstance(file_info, dict) else "")

            proc = _get(rec, "process")
            pid = getattr(proc, "id", 0) if proc else 0
            thread = _get(rec, "thread")
            tid = str(getattr(thread, "id", "")) if thread else ""

            extra = _get(rec, "extra")

            doc = {
                "@timestamp": ts_str,
                "level": str(level_name),
                "message": str(_get(rec, "message", str(record))),
                "module": str(_get(rec, "module", "")),
                "function": str(_get(rec, "function", "")),
                "file": str(file_name),
                "line": int(_get(rec, "line", 0) or 0),
                "process_id": int(pid) if str(pid).isdigit() else 0,
                "thread_id": str(tid),
                "hostname": self.hostname,
                "application": self.config.application_name,
                "extra": extra if isinstance(extra, dict) else {},
            }

            exc = _get(rec, "exception")
            if exc:
                doc["exception"] = {
                    "type": getattr(getattr(exc, "type", None), "__name__", ""),
                    "value": str(getattr(exc, "value", "")),
                    "traceback": str(getattr(exc, "traceback", "")),
                }

            return doc
        except Exception as e:
            return {
                "@timestamp": datetime.now(timezone.utc).isoformat(),
                "level": "ERROR",
                "message": f"Log parse error: {e}",
                "hostname": self.hostname,
                "application": self.config.application_name,
            }

    def _send_batch(self, documents: list) -> bool:
        if not documents or not self._check_opensearch_health():
            return False

        bulk_body = []
        for doc in documents:
            bulk_body.append(json.dumps({"index": {"_index": self.index_name}}))
            bulk_body.append(json.dumps(doc))
        bulk_data = "\n".join(bulk_body) + "\n"

        for attempt in range(self.config.max_retries):
            try:
                response = requests.post(
                    f"{self.opensearch_url}/_bulk",
                    data=bulk_data,
                    headers={"Content-Type": "application/x-ndjson"},
                    auth=self.auth, timeout=self.config.timeout,
                    verify=self.config.verify_ssl,
                )
                if response.status_code == 200:
                    return True
                if attempt < self.config.max_retries - 1:
                    time.sleep(2 ** attempt)  # back off on 429/5xx instead of retrying immediately
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    print(f"Failed to send logs after {self.config.max_retries} attempts: {e}")
                else:
                    time.sleep(2 ** attempt)
        return False

    def write(self, record):
        """Loguru sink method. Called for every log message."""
        try:
            if record is None:
                return
            document = self._format_log_record(record)
            if document:
                with self._buffer_lock:
                    self._log_buffer.append(document)
                    if len(self._log_buffer) >= self.config.batch_size:
                        self._flush_buffer()
        except Exception as e:
            print(f"OpenSearch handler error: {e}")

    def _flush_buffer(self):
        if not self._log_buffer:
            return
        buffer_copy = self._log_buffer.copy()
        self._log_buffer.clear()
        threading.Thread(target=self._send_batch, args=(buffer_copy,), daemon=True).start()

    def flush(self):
        """Manually flush pending logs."""
        with self._buffer_lock:
            self._flush_buffer()

    def close(self):
        """Stop flush worker and flush remaining logs."""
        self._stop_event.set()
        self.flush()
        if self._flush_thread and self._flush_thread.is_alive():
            self._flush_thread.join(timeout=5)


def setup_opensearch_logging(config: Optional[OpenSearchConfig] = None) -> Optional[OpenSearchHandler]:
    """
    Wire up OpenSearch logging with Loguru.

    Args:
        config: An OpenSearchConfig instance. Uses defaults if not provided.

    Returns:
        The handler instance, or None if disabled/failed.
    """
    config = config or OpenSearchConfig()

    if not config.enabled:
        logger.info("OpenSearch logging is disabled")
        return None

    try:
        handler = OpenSearchHandler(config)
        handler.create_index_if_not_exists()

        logger.add(
            handler.write,
            level="DEBUG",
            format="{time} | {level} | {name}:{function}:{line} - {message}",
            enqueue=True,
            catch=True,
        )

        setup_standard_logging_bridge()

        logger.success(f"OpenSearch logging configured. URL: {config.opensearch_url}, Index: {handler.index_name}")

        if not hasattr(logger, "_opensearch_handlers"):
            logger._opensearch_handlers = []
        logger._opensearch_handlers.append(handler)
        return handler

    except Exception as e:
        logger.error(f"Failed to setup OpenSearch logging: {e}")
        return None


def setup_standard_logging_bridge(logger_names: list = None):
    """
    Bridge standard Python logging to Loguru.
    Captures logs from uvicorn, gunicorn, fastapi, etc.
    """

    class InterceptHandler(logging.Handler):
        def emit(self, record):
            try:
                level = logger.level(record.levelname).name
            except ValueError:
                level = record.levelno
            frame, depth = logging.currentframe(), 2
            while frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back
                depth += 1
            logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

    logging.root.handlers = [InterceptHandler()]
    logging.root.setLevel(logging.INFO)

    default_loggers = [
        "uvicorn", "uvicorn.access", "uvicorn.error",
        "fastapi", "gunicorn", "gunicorn.access", "gunicorn.error",
    ]

    for logger_name in default_loggers + (logger_names or []):
        logging.getLogger(logger_name).handlers = [InterceptHandler()]
        logging.getLogger(logger_name).propagate = False


def cleanup_opensearch_logging():
    """Close all OpenSearch handlers and flush remaining logs."""
    if hasattr(logger, "_opensearch_handlers"):
        for handler in logger._opensearch_handlers:
            try:
                handler.close()
            except Exception as e:
                print(f"Error closing OpenSearch handler: {e}")
        logger._opensearch_handlers.clear()
