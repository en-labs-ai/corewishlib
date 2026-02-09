"""
corewishlib - A modular Python utility library for backend microservices.

Consolidates common patterns: configuration, logging, exceptions, responses,
database ORM, messaging (RabbitMQ/Redis), object storage (MinIO), vector DB (Milvus),
middlewares, resilience patterns, service discovery, encryption, profiling, and more.
"""

__version__ = "1.0.0"

# ---------- Configuration ----------
from corewishlib.config import SettingsLoader, get_app_settings

# ---------- Exceptions ----------
from corewishlib.exceptions import (
    CommonException,
    ValidationException,
    AuthenticationException,
    ForbiddenException,
    NotFoundException,
    ConflictException,
    RateLimitException,
    InternalServerException,
    ServiceUnavailableException,
)

# ---------- Enums ----------
from corewishlib.enums import StatusCode, ComponentStatus, ComponentErrorType

# ---------- Responses ----------
from corewishlib.responses import (
    BaseResponse,
    DataResponse,
    ErrorResponse,
    ListResponse,
    PaginatedResponse,
    success_response,
    error_response,
    paginated_response,
)

# ---------- Utils ----------
from corewishlib.utils import utc_now, utc_now_iso, utc_timestamp

__all__ = [
    # Meta
    "__version__",
    # Config
    "SettingsLoader", "get_app_settings",
    # Exceptions
    "CommonException", "ValidationException", "AuthenticationException",
    "ForbiddenException", "NotFoundException", "ConflictException",
    "RateLimitException", "InternalServerException", "ServiceUnavailableException",
    # Enums
    "StatusCode", "ComponentStatus", "ComponentErrorType",
    # Responses
    "BaseResponse", "DataResponse", "ErrorResponse", "ListResponse",
    "PaginatedResponse", "success_response", "error_response", "paginated_response",
    # Utils
    "utc_now", "utc_now_iso", "utc_timestamp",
]
