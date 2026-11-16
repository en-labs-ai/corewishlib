"""
Generic JSON-based application settings loader with multi-path fallback.

Usage:
    settings = get_app_settings()
    loader = SettingsLoader(filename="my_config.json")
    loader.add_search_path("/etc/myapp")
    settings = loader.load()
    db_host = loader.get("database.host", default="localhost")
"""

import json
import os
from typing import Any, Dict, List, Optional

from loguru import logger


class SettingsLoader:
    """
    Loads application settings from a JSON file with multi-path fallback.

    Searches for the settings file in multiple directories, making it
    resilient across different deployment environments (dev, docker, prod).

    With ``env_prefix`` set, ``get()`` lets environment variables override the
    file (12-factor style): ``get("database.host")`` with ``env_prefix="APP_"``
    first checks ``APP_DATABASE__HOST``.
    """

    def __init__(
        self,
        filename: str = "application_settings.json",
        search_paths: Optional[List[str]] = None,
        auto_discover: bool = True,
        env_prefix: Optional[str] = None,
    ):
        self.filename = filename
        self.env_prefix = env_prefix
        self._settings: Optional[Dict[str, Any]] = None
        self._file_path: Optional[str] = None
        self._search_paths: List[str] = list(search_paths or [])

        if auto_discover:
            self._add_default_search_paths()

    def load(self, reload: bool = False) -> Dict[str, Any]:
        """Load settings from the first matching file path."""
        if self._settings is not None and not reload:
            return self._settings

        for directory in self._search_paths:
            filepath = os.path.join(directory, self.filename)
            try:
                with open(filepath, "r", encoding="utf-8") as fh:
                    self._settings = json.load(fh)
                    self._file_path = os.path.abspath(filepath)
                    logger.debug(f"Settings loaded from: {self._file_path}")
                    return self._settings
            except FileNotFoundError:
                continue
            except json.JSONDecodeError as exc:
                logger.error(f"Invalid JSON in {filepath}: {exc}")
                continue

        searched = ", ".join(
            os.path.join(d, self.filename) for d in self._search_paths
        )
        raise FileNotFoundError(
            f"Could not find {self.filename} in any of: {searched}"
        )

    def get(self, dotted_key: str, default: Any = None) -> Any:
        """Retrieve a nested value using dot notation (env override first, if enabled)."""
        if self.env_prefix is not None:
            env_value = os.environ.get(self.env_prefix + dotted_key.upper().replace(".", "__"))
            if env_value is not None:
                return env_value
        settings = self.load()
        keys = dotted_key.split(".")
        current = settings
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        return current

    def add_search_path(self, path: str) -> None:
        """Add a directory to the front of the search list."""
        abs_path = os.path.abspath(path)
        if abs_path not in self._search_paths:
            self._search_paths.insert(0, abs_path)

    @property
    def file_path(self) -> Optional[str]:
        """Return the resolved path of the loaded settings file."""
        return self._file_path

    def _add_default_search_paths(self) -> None:
        """Add common locations where the settings file might live."""
        candidates = [
            os.getcwd(),
            os.path.join(os.getcwd(), ".."),
            os.path.join(os.getcwd(), "..", ".."),
            os.path.dirname(os.path.abspath(__file__)),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."),
        ]

        for candidate in candidates:
            abs_path = os.path.abspath(candidate)
            if abs_path not in self._search_paths:
                self._search_paths.append(abs_path)


_default_loader: Optional[SettingsLoader] = None


def get_app_settings(
    path: Optional[str] = None,
    filename: str = "application_settings.json",
) -> Dict[str, Any]:
    """
    Quick helper to load application settings.

    Args:
        path: Explicit path to the settings file (bypasses search).
        filename: Settings file name when searching.
    """
    global _default_loader

    if path is not None:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except FileNotFoundError:
            logger.warning(
                f"Could not find settings at specified path: {path}, "
                "falling back to auto-discovery."
            )

    if _default_loader is None or _default_loader.filename != filename:
        _default_loader = SettingsLoader(filename=filename)

    return _default_loader.load()
