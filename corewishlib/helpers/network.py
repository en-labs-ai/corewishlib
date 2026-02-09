"""
Network utility functions.
"""

import re
import socket
from loguru import logger


def get_local_ip():
    """Get the local IP address of the machine."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return None


def extract_ip_from_url(url, fallback=None):
    """Extract an IP address from a URL string."""
    try:
        match = re.search(r'\d+\.\d+\.\d+\.\d+', url)
        return match.group(0) if match else fallback
    except Exception:
        return fallback


def get_hostname():
    """Return the system hostname."""
    return socket.gethostname()


def get_mac_address():
    """Get the MAC address of the default network interface."""
    try:
        import uuid as _uuid
        mac = _uuid.getnode()
        mac_str = ':'.join(('%012x' % mac)[i:i+2] for i in range(0, 12, 2))
        return mac_str
    except Exception:
        return None
