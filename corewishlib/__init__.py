"""
corewishlib - A modular Python utility library for backend microservices.

Consolidates common patterns: configuration, logging, exceptions, responses,
database ORM, messaging (RabbitMQ/Redis), object storage (MinIO), vector DB (Milvus),
middlewares, resilience patterns, service discovery, encryption, profiling, and more.
"""

__version__ = "1.0.1"

# ---------- Configuration ----------
from corewishlib.config import SettingsLoader, get_app_settings

# ---------- Exceptions ----------
from corewishlib.exceptions import (
    CommonException,
    ValidationException,
    AuthenticationException,
    AuthorizationException,
    NotFoundException,
    BusinessException,
    ConflictException,
    RateLimitException,
    ServiceUnavailableException,
    TimeoutException,
)

# ---------- Enums ----------
from corewishlib.enums import StatusCode, ComponentStatus, ComponentErrorType

# ---------- Utils ----------
from corewishlib.utils import utc_now, utc_now_iso, utc_timestamp

# ---------- Auth (optional - requires PyJWT for JWTManager) ----------
try:
    from corewishlib.auth import JWTManager, PasswordHasher, TokenPair, AuthClaims, authorize, authorized_route, require_roles
    _HAS_AUTH = True
except ImportError:
    _HAS_AUTH = False
    JWTManager = None
    PasswordHasher = None
    TokenPair = None
    AuthClaims = None
    authorize = None
    authorized_route = None
    require_roles = None

# ---------- Responses (requires pydantic - optional) ----------
# These are imported lazily to avoid requiring pydantic as a core dependency
try:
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
    _HAS_PYDANTIC = True
except ImportError:
    _HAS_PYDANTIC = False
    BaseResponse = None
    DataResponse = None
    ErrorResponse = None
    ListResponse = None
    PaginatedResponse = None
    success_response = None
    error_response = None
    paginated_response = None

__all__ = [
    # Meta
    "__version__",
    # Config
    "SettingsLoader", "get_app_settings",
    # Exceptions
    "CommonException", "ValidationException", "AuthenticationException",
    "AuthorizationException", "NotFoundException", "BusinessException",
    "ConflictException", "RateLimitException", "ServiceUnavailableException", "TimeoutException",
    # Enums
    "StatusCode", "ComponentStatus", "ComponentErrorType",
    # Utils
    "utc_now", "utc_now_iso", "utc_timestamp",
    # Auth (optional - requires PyJWT for JWTManager)
    "JWTManager", "PasswordHasher", "TokenPair", "AuthClaims", "authorize", "authorized_route", "require_roles",
    # Responses (optional - requires pydantic)
    "BaseResponse", "DataResponse", "ErrorResponse", "ListResponse",
    "PaginatedResponse", "success_response", "error_response", "paginated_response",
]
