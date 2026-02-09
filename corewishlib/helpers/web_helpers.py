"""
HTTP file download utilities.

Usage:
    path = download_file("https://example.com/data.csv", destination_folder="data")
    download_files(["https://example.com/a.png", "https://example.com/b.png"])
"""

import os
from typing import List, Optional, Union

import requests
from loguru import logger


def download_file(
    url: str,
    destination_path: Optional[str] = None,
    destination_folder: str = "downloads",
    overwrite: bool = False,
    chunk_size: int = 8192,
    timeout: int = 60,
) -> Optional[str]:
    """
    Download a file from a URL.

    Args:
        url: Source URL.
        destination_path: Full save path (including filename).
        destination_folder: Folder used when ``destination_path`` is ``None``.
        overwrite: Replace existing files.
        chunk_size: Streaming chunk size in bytes.
        timeout: Request timeout in seconds.

    Returns:
        Path to the downloaded file, or ``None`` on failure.
    """
    try:
        if destination_path is None:
            filename = os.path.basename(url.split("?")[0])
            os.makedirs(destination_folder, exist_ok=True)
            destination_path = os.path.join(destination_folder, filename)
        else:
            parent = os.path.dirname(os.path.abspath(destination_path))
            os.makedirs(parent, exist_ok=True)

        if os.path.exists(destination_path) and not overwrite:
            logger.info(f"File already exists at {destination_path} (overwrite=False)")
            return destination_path

        logger.info(f"Downloading {url} -> {destination_path}")
        response = requests.get(url, stream=True, timeout=timeout)
        response.raise_for_status()

        with open(destination_path, "wb") as fh:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    fh.write(chunk)

        logger.info(f"Downloaded successfully: {destination_path}")
        return destination_path

    except requests.RequestException as exc:
        logger.exception(f"Failed to download {url}: {exc}")
        return None
    except Exception as exc:
        logger.exception(f"Error saving file from {url}: {exc}")
        return None


def download_files(
    urls: Union[str, List[str]],
    download_folder: str = "downloads",
    overwrite: bool = False,
) -> List[str]:
    """
    Download multiple files from a list of URLs.

    Returns:
        List of successfully downloaded file paths.
    """
    if isinstance(urls, str):
        urls = [urls]

    results: List[str] = []
    for url in urls:
        path = download_file(url, destination_folder=download_folder, overwrite=overwrite)
        if path:
            results.append(path)

    return results
