"""
Automatic Route Registration for FastAPI.
Scans a package for router/websocket modules and registers them automatically.

Usage:
    from corewishlib.routing import register_routes, register_websockets

    register_routes(app, "myapp.api.routes")
    register_websockets(app, "myapp.api.websockets")
"""

import importlib
import pkgutil
from typing import Optional

from fastapi import FastAPI, APIRouter
from loguru import logger


def register_routes(app: FastAPI, package_name: str, prefix: str = "", tags: Optional[list] = None):
    """
    Import all modules in *package_name* and register any `router` attribute found
    (APIRouter instances) on the FastAPI app.

    Args:
        app: FastAPI application.
        package_name: Dotted package path to scan (e.g. "myapp.api.routes").
        prefix: URL prefix to add to all discovered routers.
        tags: Tags to add to all discovered routers.
    """
    package = importlib.import_module(package_name)
    for importer, module_name, is_pkg in pkgutil.walk_packages(
        package.__path__, prefix=package.__name__ + "."
    ):
        try:
            mod = importlib.import_module(module_name)
            router = getattr(mod, "router", None)
            if isinstance(router, APIRouter):
                app.include_router(router, prefix=prefix, tags=tags or [])
                logger.info(f"Registered router from {module_name}")
        except Exception as e:
            logger.error(f"Failed to register router from {module_name}: {e}")


def register_websockets(app: FastAPI, package_name: str):
    """
    Import all modules in *package_name* and call any `register(app)` function found.
    Use this for websocket endpoint modules that need to attach directly to the app.

    Args:
        app: FastAPI application.
        package_name: Dotted package path to scan (e.g. "myapp.api.websockets").
    """
    package = importlib.import_module(package_name)
    for importer, module_name, is_pkg in pkgutil.walk_packages(
        package.__path__, prefix=package.__name__ + "."
    ):
        try:
            mod = importlib.import_module(module_name)
            register_fn = getattr(mod, "register", None)
            if callable(register_fn):
                register_fn(app)
                logger.info(f"Registered websocket from {module_name}")
        except Exception as e:
            logger.error(f"Failed to register websocket from {module_name}: {e}")
