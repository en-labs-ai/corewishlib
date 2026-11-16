"""
HTTP-specific exception classes.
Each maps to a standard HTTP error status code.
"""

from .base import CommonException


class ValidationException(CommonException):
    """422 - Request data failed validation."""
    def __init__(self, detail: str = "Validation failed", errors: list = None):
        super().__init__(detail, status_code=422, error_code=422, errors=errors)


class AuthenticationException(CommonException):
    """401 - Authentication failed or missing credentials."""
    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(detail, status_code=401, error_code=401)


class AuthorizationException(CommonException):
    """403 - Authenticated but not authorized."""
    def __init__(self, detail: str = "Access denied"):
        super().__init__(detail, status_code=403, error_code=403)


class NotFoundException(CommonException):
    """404 - Requested resource not found."""
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(detail, status_code=404, error_code=404)


class BusinessException(CommonException):
    """400 - Business rule violation."""
    def __init__(self, detail: str = "Business rule violation", status_code: int = 400):
        super().__init__(detail, status_code=status_code, error_code=status_code)


class RateLimitException(CommonException):
    """429 - Too many requests."""
    def __init__(self, detail: str = "Rate limit exceeded"):
        super().__init__(detail, status_code=429, error_code=429)


class ConflictException(CommonException):
    """409 - Resource conflict (duplicate, version mismatch, etc.)."""
    def __init__(self, detail: str = "Resource conflict"):
        super().__init__(detail, status_code=409, error_code=409)


class ServiceUnavailableException(CommonException):
    """503 - Service temporarily unavailable."""
    def __init__(self, detail: str = "Service unavailable"):
        super().__init__(detail, status_code=503, error_code=503)


class TimeoutException(CommonException):
    """408 - Request timed out."""
    def __init__(self, detail: str = "Request timeout"):
        super().__init__(detail, status_code=408, error_code=408)
