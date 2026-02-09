"""
Base exception class for all custom API exceptions.
"""


class CommonException(Exception):
    """
    Base exception for the application.

    Args:
        detail: Human-readable error description.
        status_code: HTTP status code to return.
        error_code: Application-specific error code (defaults to status_code).
    """

    def __init__(self, detail: str, status_code: int = 500, error_code: int = None):
        self.detail = detail
        self.status_code = status_code
        self.error_code = error_code or status_code
        super().__init__(detail)
