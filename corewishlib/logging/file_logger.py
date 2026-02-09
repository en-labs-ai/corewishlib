"""
Loguru-based logging setup with file rotation, compression, and retention.

Usage:
    setup_logging("MyService")
    setup_file_logging("my_service")
"""

import os
import sys
from typing import Optional

from loguru import logger


def setup_logging(
    service_name: str,
    log_dir: Optional[str] = None,
    rotation: str = "1 MB",
    retention: str = "15 days",
    compression: str = "zip",
    log_format: Optional[str] = None,
    enqueue: bool = True,
    level: str = "DEBUG",
    serialize: bool = False,
) -> str:
    """
    Configure loguru with file logging (rotation, compression, retention).

    Args:
        service_name: Used as part of the log file name.
        log_dir: Directory for log files.  Defaults to ``<cwd>/log``.
        rotation: When to rotate the file (e.g. "1 MB", "00:00").
        retention: How long to keep old logs (e.g. "15 days").
        compression: Compression algorithm for rotated files.
        log_format: Custom log format string.
        enqueue: If True, logging is multiprocess-safe.
        level: Minimum log level to capture.
        serialize: If True, write structured JSON logs.

    Returns:
        Absolute path to the log directory.
    """
    if log_dir is None:
        main_script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        log_dir = os.path.join(main_script_dir, "log")

    os.makedirs(log_dir, exist_ok=True)

    if log_format is None:
        log_format = (
            "{time:YYYY-MM-DD at HH:mm:ss} | {level:<8} | "
            "{name}:{function}:{line} | {message}"
        )

    log_filename = os.path.join(log_dir, f"{{time}}__{service_name}.log")

    logger.add(
        log_filename,
        format=log_format,
        rotation=rotation,
        retention=retention,
        compression=compression,
        enqueue=enqueue,
        level=level,
        serialize=serialize,
    )

    return os.path.abspath(log_dir)


def setup_file_logging(
    file_name: str,
    log_dir: Optional[str] = None,
    rotation: str = "1 MB",
    retention_days: int = 15,
    compression: str = "zip",
    log_format: Optional[str] = None,
    enqueue: bool = True,
) -> Optional[int]:
    """
    Set up a rotating log file with Loguru.

    Args:
        file_name: Base name for the log file.
        log_dir: Directory for log files.
        rotation: Max file size before rotation.
        retention_days: Days to keep old log files.
        compression: Compression format for rotated files.
        log_format: Log line format string.
        enqueue: Enable multiprocess-safe logging.

    Returns:
        The handler id returned by ``logger.add()``, or None on error.
    """
    try:
        if log_dir is None:
            main_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
            log_dir = os.path.join(main_dir, "log")

        os.makedirs(log_dir, exist_ok=True)

        if log_format is None:
            log_format = (
                "{time:YYYY-MM-DD at HH:mm:ss} | {level:<8} | "
                "{name}:{function}:{line} | {message}"
            )

        filename = os.path.join(log_dir, f"{{time}}__{file_name}.log")

        handler_id = logger.add(
            filename,
            format=log_format,
            retention=f"{retention_days} days",
            rotation=rotation,
            compression=compression,
            enqueue=enqueue,
        )
        return handler_id

    except PermissionError as exc:
        print(f"Couldn't create log file '{file_name}': {exc}")
        return None
    except Exception as exc:
        print(f"Error setting up file logging: {exc}")
        return None
