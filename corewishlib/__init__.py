"""
corewishlib - A modular Python utility library for backend microservices.

Consolidates common patterns: configuration, logging, exceptions, responses,
database ORM, messaging (RabbitMQ/Redis), object storage (MinIO), vector DB (Milvus),
middlewares, resilience patterns, service discovery, encryption, profiling, CQRS,
and AI tool calling / agents (``corewishlib.ai``).
"""

__version__ = "4.0.0"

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

# ---------- Cache ----------
from corewishlib.cache import ICacheBackend, CacheService, KeyBuilder, cached, invalidates, MemoryBackend, RedisBackend

# ---------- CQRS ----------
from corewishlib.cqrs import Command, LoggingBehavior, Mediator, PipelineBehavior, Query

# ---------- Validation (FluentValidation-style) ----------
from corewishlib.validation import RuleBuilder, ValidationBehavior, ValidationFailure, ValidationResult, Validator

# ---------- Mapping (AutoMapper-style) ----------
from corewishlib.mapping import Mapper, default_mapper

# ---------- Events ----------
from corewishlib.events import DomainEvent, EventBus, default_bus, on_event

# ---------- Pagination ----------
from corewishlib.pagination import (
    PageParams, CursorParams, PageResult, CursorResult,
    OffsetPaginator, CursorPaginator, paginate_list,
)

# ---------- Health ----------
from corewishlib.health import (
    IHealthProbe, ProbeResult, ProbeStatus,
    HealthChecker, HealthReport,
    DatabaseProbe, RedisProbe, HttpProbe, RabbitMQProbe,
)

# ---------- Tracing ----------
from corewishlib.tracing import TracingConfig, setup_tracing, get_tracer, traced, TracingMiddleware

# ---------- Kubernetes ----------
from corewishlib.kubernetes import (
    ServiceConfig, ResourceRequirements, ProbeConfig, HPAConfig, IngressConfig,
    ManifestGenerator, HelmChartGenerator,
)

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
    # Cache
    "ICacheBackend", "CacheService", "KeyBuilder", "cached", "invalidates", "MemoryBackend", "RedisBackend",
    # CQRS
    "Command", "Query", "Mediator", "PipelineBehavior", "LoggingBehavior",
    # Validation (FluentValidation-style)
    "Validator", "RuleBuilder", "ValidationFailure", "ValidationResult", "ValidationBehavior",
    # Mapping (AutoMapper-style)
    "Mapper", "default_mapper",
    # Events
    "DomainEvent", "EventBus", "default_bus", "on_event",
    # Pagination
    "PageParams", "CursorParams", "PageResult", "CursorResult",
    "OffsetPaginator", "CursorPaginator", "paginate_list",
    # Health
    "IHealthProbe", "ProbeResult", "ProbeStatus", "HealthChecker", "HealthReport",
    "DatabaseProbe", "RedisProbe", "HttpProbe", "RabbitMQProbe",
    # Tracing
    "TracingConfig", "setup_tracing", "get_tracer", "traced", "TracingMiddleware",
    # Kubernetes
    "ServiceConfig", "ResourceRequirements", "ProbeConfig", "HPAConfig", "IngressConfig",
    "ManifestGenerator", "HelmChartGenerator",
]
