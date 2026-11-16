"""
File system helper utilities: cleanup, directory management.

Usage:
    cleanup_old_files("temp_downloads", max_age_seconds=3600)
    ensure_directory("data/output")
"""

import os
import time
from typing import Optional

from loguru import logger


def ensure_directory(path: str) -> str:
    """
    Create a directory (and parents) if it doesn't exist.

    Returns:
        Absolute path to the directory.
    """
    abs_path = os.path.abspath(path)
    os.makedirs(abs_path, exist_ok=True)
    return abs_path


def cleanup_old_files(
    directory: str,
    max_age_seconds: int = 3600,
    extensions: Optional[list] = None,
) -> int:
    """
    Remove files older than ``max_age_seconds`` from a directory.

    Args:
        directory: Path to the directory to clean.
        max_age_seconds: Maximum file age in seconds (default: 1 hour).
        extensions: Optional list of file extensions to target
                    (e.g. ``[".tmp", ".log"]``).  ``None`` means all files.

    Returns:
        Number of files removed.
    """
    if not os.path.isdir(directory):
        logger.debug(f"Cleanup skipped – directory does not exist: {directory}")
        return 0

    removed = 0
    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if not os.path.isfile(filepath):
            continue

        if extensions and not any(filename.endswith(ext) for ext in extensions):
            continue

        try:
            # mtime, not ctime: ctime means "creation" on Windows but "metadata change" on Unix.
            file_age = time.time() - os.path.getmtime(filepath)
            if file_age > max_age_seconds:
                os.remove(filepath)
                removed += 1
                logger.debug(f"Cleaned up old file: {filepath}")
        except Exception as exc:
            logger.warning(f"Failed to remove {filepath}: {exc}")

    if removed:
        logger.info(f"Cleaned up {removed} old file(s) from {directory}")
    return removed
