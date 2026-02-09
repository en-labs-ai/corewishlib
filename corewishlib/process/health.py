"""
Health Tracker for monitoring component status across the application.
Tracks component health states for use with health-check endpoints.

Usage:
    from corewishlib.process import HealthTracker
    tracker = HealthTracker()
    tracker.set_healthy("database")
    tracker.set_unhealthy("redis", "Connection refused")
    print(tracker.summary())
"""

import threading
import time
from typing import Dict, Any, Optional
from enum import Enum


class ComponentHealth(Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    INITIALIZING = "initializing"
    UNKNOWN = "unknown"


class HealthTracker:
    """Thread-safe tracker for monitoring component health."""

    def __init__(self):
        self._components: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def set_healthy(self, component: str):
        with self._lock:
            self._components[component] = {
                "status": ComponentHealth.HEALTHY, "message": None, "updated_at": time.time(),
            }

    def set_unhealthy(self, component: str, message: str = None):
        with self._lock:
            self._components[component] = {
                "status": ComponentHealth.UNHEALTHY, "message": message, "updated_at": time.time(),
            }

    def set_initializing(self, component: str):
        with self._lock:
            self._components[component] = {
                "status": ComponentHealth.INITIALIZING, "message": None, "updated_at": time.time(),
            }

    def is_healthy(self, component: str = None) -> bool:
        with self._lock:
            if component:
                c = self._components.get(component)
                return c is not None and c["status"] == ComponentHealth.HEALTHY
            return all(c["status"] == ComponentHealth.HEALTHY for c in self._components.values())

    def summary(self) -> Dict[str, Any]:
        with self._lock:
            components = {}
            for name, info in self._components.items():
                components[name] = {
                    "status": info["status"].value,
                    "message": info["message"],
                }
            overall = all(i["status"] == ComponentHealth.HEALTHY for i in self._components.values())
            return {
                "overall": "healthy" if overall else "unhealthy",
                "components": components,
            }
