# corewishlib

`corewishlib` is a modular Python library for backend and microservice projects. It groups together common building blocks such as settings loading, structured exceptions, FastAPI middlewares, SQLAlchemy helpers, RabbitMQ and Redis utilities, MinIO storage, Milvus vector search, resilience primitives, caching, domain events, pagination, distributed tracing, deep health checks, Kubernetes/Helm generation, LLM tool calling and agents (Claude, OpenAI-compatible servers, LangGraph), and small operational utilities.

The package is intentionally split into focused modules, so you can install only what you need and import only the pieces your service uses.

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Table of Contents

- [What Is Included](#what-is-included)
- [Installation](#installation)
- [Project Generator](#project-generator)
- [Quick Start](#quick-start)
- [Top-Level Imports](#top-level-imports)
- [Module Documentation](#module-documentation)
  - [Cache](#cache)
  - [CQRS](#cqrs)
  - [Validation](#validation)
  - [Mapping](#mapping)
  - [Events](#events)
  - [Pagination](#pagination)
  - [Health](#health)
  - [Tracing](#tracing)
  - [Kubernetes](#kubernetes)
  - [AI: Tool Calling and Agents](#ai-tool-calling-and-agents)
- [Optional Dependency Map](#optional-dependency-map)
- [Practical Notes](#practical-notes)
- [Development](#development)
- [Requirements](#requirements)
- [License](#license)

## What Is Included

- `config`: JSON settings loader with multi-path discovery and dotted-key access
- `logging`: Loguru file logging plus optional OpenSearch shipping
- `exceptions`: reusable application and HTTP-style exceptions
- `responses`: Pydantic response models and helpers for API endpoints
- `auth`: JWT management and password hashing helpers
- `database`: SQLAlchemy engine/session helpers, base models, mixins, and repository pattern — sync (`RepositoryBase`, `session_scope`) and async (`AsyncRepositoryBase`, `UnitOfWork`)
- `messaging.rabbitmq`: RabbitMQ publisher, consumer base class, and settings DTO
- `messaging.redis`: Redis Sentinel helpers, Pub/Sub manager, and scan helpers
- `storage`: async MinIO service, sync MinIO service, and generic vector database wrappers for Milvus and Weaviate
- `middlewares`: FastAPI/Starlette middlewares for auth, CORS, compression, logging, health, rate limiting, request-id correlation, security headers, and exception handling
- `resilience`: retry with jittered backoff, a three-state circuit breaker (`CircuitBreakerPolicy`), `with_timeout`, a connection health-checker, and a retry queue
- `crypto`: AES-256-GCM authenticated encryption (`AESGCMCipher`) plus the legacy CBC helper
- `process`: multiprocessing manager and health tracker
- `profiler`: lightweight timing and memory profiling
- `routing`: automatic FastAPI router and websocket registration
- `coordinator`: lifecycle base class for long-running services
- `dto`: event, response, and MassTransit DTOs
- `helpers`: async, file, web, conversion, network, signal, and FPS helpers
- `deduplication`: time-window duplicate suppression
- `utils`: UTC datetime helpers (aware and naive-UTC for database columns)
- `enums`: shared status and component enums
- `project_generator`: CLI scaffold for onion-architecture FastAPI services
- `cache`: Redis and in-memory cache with `@cached` decorator, `ICacheBackend` protocol, and TTL management
- `cqrs`: `Command`/`Query` markers, an async `Mediator` with handler auto-discovery, and `PipelineBehavior` for cross-cutting logic (MediatR style)
- `validation`: fluent `Validator`/`rule_for(...)` rules plus a `ValidationBehavior` pipeline behavior (FluentValidation style)
- `mapping`: `Mapper`/`create_map()`/`map()` entity-to-DTO conversion with precomputed field profiles (AutoMapper style)
- `events`: async in-process domain event bus with `@on_event` decorator (Observer / DDD pattern)
- `pagination`: offset and cursor pagination with `PageParams`, `PageResult`, and SQLAlchemy helpers
- `health`: pluggable deep health probe system — database, Redis, HTTP, and RabbitMQ probes with `HealthChecker`
- `tracing`: OpenTelemetry distributed tracing with `@traced` decorator, `TracingMiddleware`, and `setup_tracing`
- `kubernetes`: Kubernetes manifest and Helm chart generator from a single `ServiceConfig` dataclass
- `ai`: `@tool` function calling, a provider-neutral `Agent` loop, Claude and OpenAI-compatible model adapters, and LangGraph agents built from the same tools

## Installation

### Core

```bash
pip install corewishlib
```

Core install includes:

- `loguru`
- `requests`

### Optional Extras

Install extras only for the modules you plan to use:

```bash
pip install corewishlib[fastapi]
pip install corewishlib[database]
pip install corewishlib[database-async]   # AsyncRepositoryBase / UnitOfWork
pip install corewishlib[postgres]
pip install corewishlib[rabbitmq]
pip install corewishlib[redis]
pip install corewishlib[minio]
pip install corewishlib[vectordb]
pip install corewishlib[weaviate]
pip install corewishlib[opensearch]
pip install corewishlib[crypto]
pip install corewishlib[auth]
pip install corewishlib[consul]
pip install corewishlib[migrations]
pip install corewishlib[compression]
pip install corewishlib[tracing]
pip install corewishlib[kubernetes]
pip install corewishlib[health]
pip install corewishlib[ai]               # Claude (anthropic SDK)
pip install corewishlib[ai-openai]        # OpenAI and OpenAI-compatible servers
pip install corewishlib[langgraph]        # LangGraph agents
pip install corewishlib[all]
```

The `ai` and `langgraph` extras need Python 3.10+ (a requirement of those SDKs); everything else runs on 3.9+.

## Project Generator

`corewishlib` now includes a CLI scaffold generator for backend-first FastAPI services.

Create a new project:

```bash
corewishlib-api create my_service
```

Create it in a custom parent directory:

```bash
corewishlib-api create my_service --output ./services
corewishlib-api create my_service --docker --devcontainer
corewishlib-api create my_service --no-auth
corewishlib-api create my_service --no-persistence
corewishlib-api create my_service --no-redis --no-rabbitmq --no-minio
corewishlib-api create my_service --no-vectordb --no-consul --no-opensearch
corewishlib-api create my_service --no-tracing
corewishlib-api create my_service --minimal
corewishlib-api create my_service --api-only
corewishlib-api create my_service --worker
corewishlib-api create my_service --api-only --ai
```

The generator is full-featured by default. The CLI flags are subtractive, so options like `--no-auth`, `--no-persistence`, `--no-redis`, `--no-rabbitmq`, `--no-minio`, `--no-vectordb`, `--no-consul`, `--no-opensearch`, and `--no-tracing` remove those parts from the scaffold instead of enabling them.

Preset shortcuts are also available:

- `--minimal`: no auth, no persistence, no optional integrations, and no tracing
- `--api-only`: keeps auth and persistence, removes optional integrations
- `--worker`: keeps persistence plus Redis/RabbitMQ, removes auth-facing and non-worker integrations

The one additive flag is `--ai`: it adds an AI assistant feature slice — a `POST /assistant/ask` endpoint backed by a tool-calling agent (`corewishlib.ai`) whose tools go through the same repository ports as the rest of the application. It works with Claude or any OpenAI-compatible model (chosen in `.env`), stays disabled until `ENABLE_AI=true`, and its tests script the model so they never call a real provider. It combines with any preset.

Without `--ai` the generated template is purely backend-focused and contains no AI code. It includes:

- onion architecture with `domain`, `application`, `infrastructure`, and `api`
- CQRS application layer grouped per entity (`application/<entity>/commands` and `application/<entity>/queries`), one handler per use case, dispatched through `corewishlib.cqrs.Mediator`
- full CRUD example use cases (create/get/list/update/delete) ready to copy for new entities
- .NET-style service ports: interfaces in `application/common`, concrete adapters in `infrastructure/services` (with an `IEmailSender` example)
- a `src`-layout project structure with comments and docstrings throughout
- a FastAPI app factory with OpenTelemetry tracing bootstrap in the lifespan
- `corewishlib` middleware stack, including `X-Request-ID` correlation and baseline security headers on every response
- automatic route and websocket registration (strict: a route module that fails to import stops startup)
- relational DB setup in modern SQLAlchemy 2.0 style (`DeclarativeBase`, `Mapped`, `select()`)
- JWT auth with register/login/refresh/logout/current-user endpoints
- Alembic migrations and seed command scaffold
- persisted refresh-session storage in the database, with optional Redis cache when Redis is enabled
- role-based authorization helper for FastAPI endpoints
- example domain entities, repository contracts, DTOs, and command/query handlers
- in-process domain event bus (`EventBus`) in every generated container
- a ready-to-run pytest suite (isolated test client, throwaway SQLite database)
- `ruff` and `pytest` configuration plus a `dev` extra (`pip install -e .[dev]`); the scaffold passes its own `ruff check` and `pytest` out of the box
- a feature-aware `README.md` documenting structure, endpoints, and commands
- optional integration bootstrap modules for Redis, RabbitMQ, MinIO, vector DB, Consul, and OpenSearch
- vector DB bootstrap that supports both Milvus and Weaviate
- optional Docker (python:3.12-slim) and devcontainer scaffolding

Generated project shape:

```text
my_service/
  main.py
  pyproject.toml
  .env.example
  alembic/
  scripts/
  tests/
  src/my_service/
    api/
    application/
    domain/
    infrastructure/
```

## Quick Start

This example uses only the core package plus `fastapi`.

```python
from fastapi import FastAPI
from loguru import logger

from corewishlib.config import SettingsLoader
from corewishlib.logging import setup_logging
from corewishlib.middlewares import MiddlewareStack
from corewishlib.responses import success_response

settings = SettingsLoader(filename="application_settings.json").load()

setup_logging(service_name="example-api", level="INFO")

app = FastAPI()

MiddlewareStack.apply(
    app,
    health=True,
    logging=True,
    exception_handler=True,
    cors=True,
)

@app.get("/ping")
def ping():
    logger.info("Ping request served")
    return success_response(message="pong", data={"service": "example-api"})
```

## Top-Level Imports

The package root exports only a subset of the library:

```python
from corewishlib import (
    __version__,
    SettingsLoader,
    get_app_settings,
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
    StatusCode,
    ComponentStatus,
    ComponentErrorType,
    utc_now,
    utc_now_iso,
    utc_now_naive,
    utc_timestamp,
)
```

If `pydantic` is installed, the root package also exposes:

```python
from corewishlib import (
    BaseResponse,
    DataResponse,
    ErrorResponse,
    ListResponse,
    PaginatedResponse,
    success_response,
    error_response,
    paginated_response,
)
```

The root package also exposes the new modules directly:

```python
from corewishlib import (
    # Cache
    ICacheBackend, CacheService, MemoryBackend, RedisBackend, cached, invalidates,
    # CQRS
    Command, Query, Mediator,
    # Events
    DomainEvent, EventBus, default_bus, on_event,
    # Pagination
    PageParams, CursorParams, PageResult, CursorResult,
    OffsetPaginator, CursorPaginator, paginate_list,
    # Health
    IHealthProbe, ProbeResult, ProbeStatus,
    HealthChecker, HealthReport,
    DatabaseProbe, RedisProbe, HttpProbe, RabbitMQProbe,
    # Tracing
    TracingConfig, setup_tracing, get_tracer, traced, TracingMiddleware,
    # Kubernetes
    ServiceConfig, ResourceRequirements, ProbeConfig, HPAConfig, IngressConfig,
    ManifestGenerator, HelmChartGenerator,
)
```

For everything else, import from the relevant submodule.

## Module Documentation

### Configuration

Use `SettingsLoader` when your service reads JSON configuration from a file and may need to search several directories.

```python
from corewishlib.config import SettingsLoader, get_app_settings

loader = SettingsLoader(
    filename="application_settings.json",
    search_paths=["./config", "/etc/my-service"],
)

settings = loader.load()

db_host = loader.get("database.host", default="localhost")
db_port = loader.get("database.port", default=5432)
feature_enabled = loader.get("features.example", default=False)
print(loader.file_path)

same_settings = get_app_settings(filename="application_settings.json")
```

Behavior:

- `load()` returns the first valid JSON file found in the search path list
- `get("a.b.c")` walks nested dictionaries with dot notation
- `add_search_path(path)` prepends a new directory to the search order
- `get_app_settings(path="...")` can load a specific file directly
- if no settings file is found, `FileNotFoundError` is raised

Example `application_settings.json`:

```json
{
  "database": {
    "url": "postgresql+psycopg2://user:pass@localhost/appdb",
    "pool_size": 10
  },
  "rabbitmq": {
    "host": "localhost",
    "port": 5672
  },
  "logging": {
    "level": "INFO"
  }
}
```

### Logging

#### File Logging

`setup_logging()` is the higher-level helper. It creates a rotating Loguru file sink and returns the log directory path.

```python
from corewishlib.logging import setup_logging
from loguru import logger

log_dir = setup_logging(
    service_name="billing-service",
    log_dir="./logs",
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    level="INFO",
)

logger.info("Logging ready")
print(log_dir)
```

`setup_file_logging()` is a simpler variant that returns the Loguru handler id:

```python
from corewishlib.logging import setup_file_logging

handler_id = setup_file_logging(
    file_name="worker",
    log_dir="./logs",
    rotation="5 MB",
    retention_days=7,
)
```

#### OpenSearch Logging

If you install `corewishlib[opensearch]`, you can batch Loguru records into OpenSearch using the bulk API.

```python
from loguru import logger
from corewishlib.logging import (
    OpenSearchConfig,
    setup_opensearch_logging,
    cleanup_opensearch_logging,
)

config = OpenSearchConfig(
    opensearch_url="https://opensearch.local:9200",
    username="admin",
    password="admin",
    base_index_name="billing-logs",
    application_name="billing-service",
    verify_ssl=False,
    batch_size=100,
    flush_interval=5,
)

handler = setup_opensearch_logging(config)

logger.info("This log can be forwarded to OpenSearch")

cleanup_opensearch_logging()
```

OpenSearch notes:

- the handler starts a background flush thread
- the library tries to create an index template and lifecycle policy
- `setup_standard_logging_bridge()` is called automatically so standard `logging` output from frameworks can flow into Loguru
- call `cleanup_opensearch_logging()` during shutdown to flush remaining records

### Exceptions

The library defines a shared base exception plus common HTTP-style variants.

```python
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

def get_user(user_id: str):
    if not user_id:
        raise ValidationException("user_id is required")
    if user_id == "blocked":
        raise AuthorizationException("Access denied")
    raise NotFoundException(f"User {user_id} not found")
```

Each custom exception includes:

- `detail`
- `status_code`
- `error_code`

That makes them a good fit for the built-in exception middleware.

### Responses

If you install `corewishlib[fastapi]`, the `responses` module gives you Pydantic response models plus small helper constructors.

`DataResponse`, `ListResponse` and `PaginatedResponse` are generic: `response_model=DataResponse[UserDTO]` documents the payload type in OpenAPI and validates it, while the bare class (`DataResponse`) keeps accepting any payload.

```python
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

ok = success_response(message="Saved", data={"id": "123"})
bad = error_response(message="Save failed", data={"reason": "duplicate"})

items = paginated_response(
    items=[{"id": 1}, {"id": 2}],
    total=25,
    page=1,
    page_size=10,
)
```

Important details:

- `success_response()` returns `DataResponse`
- `error_response()` also returns `DataResponse`, but with `success=False`
- `paginated_response()` expects `items`, not `data`
- `PaginatedResponse` contains `items`, `total`, `page`, `page_size`, and `total_pages`

FastAPI example:

```python
from fastapi import FastAPI
from corewishlib.responses import success_response, paginated_response

app = FastAPI()

@app.get("/healthz")
def healthz():
    return success_response(message="healthy", data={"ok": True})

@app.get("/users")
def list_users():
    users = [{"id": "u1"}, {"id": "u2"}]
    return paginated_response(items=users, total=2, page=1, page_size=10)
```

### Auth

Install `corewishlib[auth]`.

```python
from corewishlib.auth import JWTManager, PasswordHasher

hasher = PasswordHasher()
hashed_password = hasher.hash_password("ChangeMe123!")
assert hasher.verify_password("ChangeMe123!", hashed_password)

jwt_manager = JWTManager(
    secret_key="development-secret",
    issuer="my-service",
    audience="my-clients",
    access_token_expire_minutes=30,
    refresh_token_expire_days=7,
)

token_pair = jwt_manager.create_token_pair(
    subject="user-123",
    username="user@example.com",
    roles=["admin", "user"],
)

access_payload = jwt_manager.verify_token(token_pair.access_token, expected_type="access")
refresh_payload = jwt_manager.verify_token(token_pair.refresh_token, expected_type="refresh")
```

The auth helpers are intentionally framework-agnostic so you can use them in FastAPI routes, background workers, or service-to-service auth flows.

If you want an authorization style that feels close to .NET `[Authorize]`, install `corewishlib[fastapi]` and use the FastAPI helpers:

```python
from fastapi import APIRouter

from corewishlib.auth import authorize

from myapp.api.dependencies import get_current_user


router = APIRouter()


@router.get("/profile", dependencies=[authorize(get_current_user)])
async def profile():
    return {"ok": True}


@router.get("/admin", dependencies=[authorize(get_current_user, roles=["admin"])])
async def admin_only():
    return {"ok": True}
```

That is the closest FastAPI equivalent to `[Authorize]` and `[Authorize(Roles = "Admin")]`.

If you prefer to keep authorization attached directly to the route decorator, `authorized_route(...)` is also available:

```python
from fastapi import APIRouter

from corewishlib.auth import authorized_route

from myapp.api.dependencies import get_current_user


router = APIRouter()


@authorized_route(
    router.get,
    "/admin-reports",
    current_user_dependency=get_current_user,
    roles=["admin"],
)
async def admin_reports():
    return {"ok": True}
```

### Database

Install `corewishlib[database]` or `corewishlib[postgres]` before using this module.

#### Engine and Session Helpers

```python
from corewishlib.database import create_db_session, get_engine, Base

DATABASE_URL = "postgresql+psycopg2://user:pass@localhost/appdb"

engine = get_engine(DATABASE_URL, pool_size=10, max_overflow=20, echo=False)
session = create_db_session(DATABASE_URL, base=Base, auto_create_tables=False)
```

#### Base Models and Mixins

```python
from sqlalchemy import Column, String
from corewishlib.database import BaseModel, TimestampMixin, SoftDeleteMixin, RetryMixin, StatusMixin

class Job(BaseModel, TimestampMixin, SoftDeleteMixin, RetryMixin, StatusMixin):
    __tablename__ = "jobs"

    name = Column(String, nullable=False)
```

What the mixins add:

- `BaseModel`: UUID primary key named `id` and `to_dict()`
- `TimestampMixin`: `created_at`, `updated_at`
- `SoftDeleteMixin`: `is_deleted`, `deleted_at`, plus `soft_delete()` and `restore()`
- `RetryMixin`: `is_processing`, `last_retry_at`, `next_retry_at`
- `StatusMixin`: `is_finished`, `is_success`, `error_message`

#### Repository Pattern

```python
from corewishlib.database import RepositoryBase

class JobRepository(RepositoryBase[Job]):
    def __init__(self, session):
        super().__init__(session, Job)

repo = JobRepository(session)

job = Job(name="import-catalog")
job_id = repo.add(job)

fetched = repo.get_by_id(job_id)
all_jobs = repo.get_all()
recent_jobs = repo.get_all(limit=10, order_by=Job.created_at.desc())
first = repo.first_by(name="import-catalog")
exists = repo.exists(name="import-catalog")
count = repo.count()
page = repo.paginate(page=1, per_page=20)

updated = repo.update(job_id, name="import-pricing")
deleted = repo.delete(job_id)
```

Retry/status helpers on the repository assume your model has the relevant mixin fields:

```python
next_job = repo.get_next_unprocessed()
repo.mark_processing(job_id, True)
repo.update_status(job_id, is_finished=False, success=False, error_message="temporary error")
retryable = repo.get_failed_for_retry()
```

#### Session Scope

```python
from corewishlib.database import create_session_factory, session_scope, RepositoryBase

SessionLocal = create_session_factory(DATABASE_URL)        # one per application

with session_scope(SessionLocal) as session:                # commit on success, rollback on error, always closed
    users = RepositoryBase(session, User, auto_commit=False) # several writes, one transaction
    users.add(User(name="Ada"))
    users.add(User(name="Grace"))
```

`RepositoryBase` commits after each write by default; `auto_commit=False` only flushes so the surrounding scope decides. A failed commit always rolls the session back, so it stays usable.

#### Async Repository and Unit of Work

Install `corewishlib[database-async]` plus an async driver (`asyncpg`, `aiosqlite`, ...).

```python
from corewishlib.database import AsyncRepositoryBase, UnitOfWork, create_async_session_factory

SessionLocal = create_async_session_factory("postgresql+asyncpg://user:pass@localhost/appdb")

class UserRepository(AsyncRepositoryBase[User]):
    model_class = User

    async def get_by_email(self, email: str) -> User | None:
        return await self.first_by(email=email)

async with UnitOfWork(SessionLocal) as uow:
    users = uow.repository(UserRepository)
    await users.add(User(email="ada@example.com"))
    await uow.commit()      # nothing is persisted without this; leaving the block rolls back
```

Async repositories never commit themselves (they only flush), so any number of repositories can share one atomic transaction — the EF Core `DbContext.SaveChangesAsync()` model. For a single repository, `async with async_session_scope(SessionLocal) as session:` commits on exit.

#### Migrations and Seeding

Install `corewishlib[migrations]` when you want Alembic helpers.

```python
from corewishlib.database import (
    MigrationConfig,
    SeederRegistry,
    create_migration,
    upgrade_database,
    downgrade_database,
)

migration_config = MigrationConfig(
    config_path="alembic.ini",
    script_location="alembic",
    db_url="sqlite:///./app.db",
)

upgrade_database(migration_config, revision="head")
create_migration(migration_config, message="add users table", autogenerate=True)

registry = SeederRegistry()

def seed_users(session, **kwargs):
    ...

registry.register("users", seed_users)
```

### RabbitMQ Messaging

Install `corewishlib[rabbitmq]`.

#### Settings

```python
from corewishlib.messaging.rabbitmq import RabbitMQSettings

settings = RabbitMQSettings(
    host="localhost",
    port=5672,
    username="guest",
    password="guest",
)

same_settings = RabbitMQSettings.from_dict({
    "host": "localhost",
    "port": 5672,
    "userName": "guest",
    "password": "guest",
})
```

#### Publisher

```python
from corewishlib.messaging.rabbitmq import RabbitMQPublisher

publisher = RabbitMQPublisher(settings)

publisher.publish(
    exchange="events",
    message={"event": "user.created", "user_id": "123"},
    routing_key="user.created",
    persistent=True,
)

publisher.publish_mass_transit(
    exchange="MyNamespace:UserCreated",
    message={"user_id": "123", "email": "user@example.com"},
)

publisher.close()
```

#### Consumer Base Class

Subclass `ConsumerBase` and implement `on_message`.

```python
import json

from corewishlib.messaging.rabbitmq import ConsumerBase

class UserCreatedConsumer(ConsumerBase):
    def on_message(self, channel, method, properties, body):
        payload = json.loads(body)
        print("received", payload)
        channel.basic_ack(delivery_tag=method.delivery_tag)

consumer = UserCreatedConsumer(
    queue_name="user-created",
    exchange_name="events",
    settings=settings,
    exchange_type="fanout",
    prefetch_count=10,
)

consumer.connect()
consumer.start_listening_messages()
```

Consumer notes:

- queue binding is handled inside `_start_consumer()`
- acknowledgements are manual, so your `on_message` implementation must call `basic_ack()` or `basic_nack()`
- the base class reconnects on common RabbitMQ connection/channel failures

### Redis

Install `corewishlib[redis]`.

#### Sentinel Connections

```python
from corewishlib.messaging.redis import (
    parse_sentinel_connection_string,
    get_redis_sentinel_client,
)

config = parse_sentinel_connection_string(
    "127.0.0.1:26379,127.0.0.2:26379,serviceName=mymaster,password=secret"
)

sentinel, redis_client = await get_redis_sentinel_client(config)
```

#### Pub/Sub Manager

`RedisPubSubManager` is async and expects:

- an already-created async Redis client
- a list of channels or patterns
- an async handler that receives the raw message dict

```python
from corewishlib.messaging.redis import RedisPubSubManager

async def handle_message(message):
    print(message)

manager = RedisPubSubManager(
    redis_client=redis_client,
    channels=["events:*"],
    handler=handle_message,
    use_patterns=True,
    project_name="billing-service",
)

await manager.run()
```

#### Scan Helpers

```python
from corewishlib.messaging.redis import fetch_hash_data, scan_hashes, scan_keys

hash_data = await fetch_hash_data(redis_client, "user:123")

items = await scan_hashes(redis_client, "user:*")
keys = await scan_keys(redis_client, "user:*")
```

`scan_hashes()` notes:

- if `data_field="data"` exists, it is parsed with `ast.literal_eval`
- if you want raw hash dictionaries, pass `data_field=None`
- you can also provide `parse_fn` to transform each hash record yourself

### MinIO / S3-Compatible Storage

Install `corewishlib[minio]`.

#### Async MinIO Service

The async service wraps the blocking MinIO client with a thread pool so it can be used inside async code.

```python
from datetime import timedelta

from corewishlib.storage import MinioConfig, MinioService

config = MinioConfig(
    host="localhost",
    port=9000,
    access_key="minioadmin",
    secret_key="minioadmin",
    bucket_name="uploads",
    secure=False,
)

service = MinioService(config)

object_name = await service.upload_file(
    data=b"hello world",
    folder="documents",
    filename="hello.txt",
    content_type="text/plain",
    metadata={"source": "example"},
)

downloaded = await service.download_file(object_name)
exists = await service.file_exists(object_name)
listing = await service.list_objects(prefix="documents/")
url = await service.get_presigned_url(object_name, expires=timedelta(minutes=30))
health = await service.health_check()

json_object = await service.upload_json(
    {"user_id": "u1", "status": "active"},
    folder="documents",
    filename="user.json",
)
payload = await service.download_json(json_object)

await service.delete_file(object_name)
service.close()
```

#### Sync MinIO Service

```python
from corewishlib.storage import MinioSyncSettings, MinioSyncService

settings = MinioSyncSettings(
    host="localhost",
    port="9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    bucket_name="uploads",
    secure=False,
)

service = MinioSyncService(settings)
service.ensure_bucket()

service.upload_file("local.txt", object_name="docs/local.txt", content_type="text/plain")
path = service.download_file("docs/local.txt", destination_folder="./downloads")
exists = service.object_exists("docs/local.txt")
objects = service.list_objects(prefix="docs/")
service.delete_object("docs/local.txt")
```

### Vector Database

Install `corewishlib[vectordb]` for Milvus and Weaviate support together, or `corewishlib[weaviate]` if you only need Weaviate.

The storage module now exposes:

- `VectorDBService`: generic facade that chooses a backend from the config type
- `VectorDBConfig`: backwards-compatible alias for `MilvusVectorDBConfig`
- `MilvusVectorDBConfig` and `MilvusVectorDBService`
- `WeaviateVectorDBConfig` and `WeaviateVectorDBService`

#### Milvus Example

```python
import numpy as np
from pymilvus import DataType

from corewishlib.storage import MilvusVectorDBConfig, VectorDBService

config = MilvusVectorDBConfig(
    host="localhost",
    port=19530,
    collection_name="product_embeddings",
    dimension=4,
    extra_fields=[
        {"name": "product_id", "dtype": DataType.VARCHAR, "max_length": 64},
        {"name": "category", "dtype": DataType.VARCHAR, "max_length": 64},
    ],
)

db = VectorDBService(config)

vectors = np.array([
    [0.1, 0.2, 0.3, 0.4],
    [0.5, 0.1, 0.2, 0.9],
], dtype=float)

await db.insert(
    vectors,
    extra_data={
        "product_id": ["p1", "p2"],
        "category": ["books", "electronics"],
    },
)

results = await db.search(
    query_vector=[0.1, 0.2, 0.3, 0.4],
    limit=5,
    output_fields=["product_id", "category"],
    filter_expr='category == "books"',
)

rows = await db.query('category == "books"', output_fields=["id", "product_id"])
await db.delete_by_expr('category == "books"')
total = await db.count()
health = await db.health_check()
await db.close()
```

Behavior shared by both backends:

- the Milvus and Weaviate SDKs are synchronous; every method runs its SDK call in a worker thread, so a slow search never blocks the event loop
- by default a failed operation is logged and reported through the return value (`False` / `[]` / `None`), which looks the same as "no matches". Set `raise_on_error=True` on the config to get the original exception instead — recommended in request handlers
- vectors may be a numpy array, one flat list, or a list of lists / tuples / numpy rows
- `async with VectorDBService(config) as db:` closes the connection on exit
- the storage package imports each backend lazily, so `corewishlib[vectordb]` does not require `minio` (and vice versa)

Milvus notes:

- `flush_on_insert=True` (default) persists after every `insert()`; set it to False for frequent writes — forcing a flush per call is slow and creates many small segments
- a non-default connection `alias` is honoured for the collection as well as the connection
- extra field definitions are passed directly into `FieldSchema`
- `dtype` values should be valid `pymilvus.DataType` constants
- `insert()` requires data for every configured extra field

#### Weaviate Example

```python
import numpy as np
from weaviate.classes.query import Filter

from corewishlib.storage import WeaviateVectorDBConfig, VectorDBService

config = WeaviateVectorDBConfig(
    http_host="localhost",
    http_port=8080,
    http_secure=False,
    grpc_host="localhost",
    grpc_port=50051,
    grpc_secure=False,
    collection_name="ProductEmbeddings",
    dimension=4,
    extra_fields=[
        {"name": "product_id", "dtype": "text"},
        {"name": "category", "dtype": "text"},
        {"name": "price", "dtype": "number"},
    ],
)

db = VectorDBService(config)

vectors = np.array([
    [0.1, 0.2, 0.3, 0.4],
    [0.5, 0.1, 0.2, 0.9],
], dtype=float)

await db.insert(
    vectors,
    extra_data={
        "product_id": ["p1", "p2"],
        "category": ["books", "electronics"],
        "price": [9.99, 29.99],
    },
)

results = await db.search(
    query_vector=[0.1, 0.2, 0.3, 0.4],
    limit=5,
    output_fields=["product_id", "category", "price"],
    filters=Filter.by_property("category").equal("books"),
)

rows = await db.query(
    filter_expr=None,
    output_fields=["product_id", "category", "price"],
    filters=Filter.by_property("price").greater_than(5),
    limit=10,
)

await db.delete_by_expr(
    filter_expr=None,
    filters=Filter.by_property("category").equal("books"),
)

health = await db.health_check()
await db.close()
```

Weaviate notes:

- the implementation uses the Weaviate Python client v4 connection and collections APIs
- the collection is created automatically with self-provided vectors by default
- for Weaviate, pass official `Filter` objects through the `filters=` argument on `search()`, `query()`, and `delete_by_expr()`
- `extra_fields` accept simple strings such as `"text"`, `"int"`, `"number"`, `"bool"`, and their array variants
- Weaviate search results include both `score` and `distance`; both hold the vector *distance* (lower is closer), whereas Milvus `score` is its metric value (for `COSINE`, higher is closer) — do not compare scores across backends
- a partially failed batch insert is reported as a failure, never as success

#### Generic Usage Pattern

```python
from corewishlib.storage import VectorDBService, MilvusVectorDBConfig, WeaviateVectorDBConfig

milvus = VectorDBService(MilvusVectorDBConfig(collection_name="vectors"))
weaviate = VectorDBService(WeaviateVectorDBConfig(collection_name="Vectors"))
```

### FastAPI Middlewares

Install `corewishlib[fastapi]`. For Brotli compression, also install `corewishlib[compression]`.

#### Apply a Full Stack

```python
from fastapi import FastAPI
from corewishlib.middlewares import MiddlewareStack

app = FastAPI()

MiddlewareStack.apply(
    app,
    health=True,
    health_path="/health",
    service_name="orders-api",
    service_version="1.0.0",
    logging=True,
    log_excluded_paths=["/health", "/metrics"],
    exception_handler=True,
    debug=False,
    cors=True,
    cors_origins=["https://example.com"],
    cors_allow_credentials=True,
    auth=True,
    auth_keys=["secret-key"],
    auth_exempt=["/docs", "/redoc", "/openapi.json", "/health"],
    auth_header="X-API-Key",
    rate_limit=True,
    rate_limit_rpm=120,
    compression=True,
    compression_min_size=1024,
    security_headers=True,   # nosniff, frame-deny, no-referrer, CORP
    hsts=False,              # set True only when always served over HTTPS
)
```

#### Individual Middlewares

```python
from corewishlib.middlewares import (
    AuthMiddleware,
    CompressionMiddleware,
    CORSMiddleware,
    ExceptionHandlerMiddleware,
    HealthCheckMiddleware,
    LoggingMiddleware,
    RateLimitMiddleware,
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
)

app.add_middleware(HealthCheckMiddleware, path="/health", service_name="orders-api", version="1.0.0")
app.add_middleware(LoggingMiddleware, excluded_paths=["/health"])
app.add_middleware(ExceptionHandlerMiddleware, debug=True)
app.add_middleware(CORSMiddleware, allow_origins=["https://example.com"])
app.add_middleware(AuthMiddleware, api_keys=["secret-key"])
app.add_middleware(RateLimitMiddleware, requests_per_minute=60)
app.add_middleware(CompressionMiddleware, minimum_size=500)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware, hsts=True)
```

Middleware behavior summary:

- `AuthMiddleware`: accepts API key from configured header, `Authorization: Bearer ...`, or `api_key` query parameter; keys are compared in constant time
- `CORSMiddleware`: Starlette's spec-compliant implementation with corewishlib's defaults — origins that are not allowed get no CORS headers, preflights are answered correctly, and `Vary: Origin` is set
- `HealthCheckMiddleware`: intercepts the health path and returns service metadata with uptime
- `RateLimitMiddleware`: in-memory token bucket per client IP with idle-bucket eviction, `X-RateLimit-*` headers, and `Retry-After` on 429. Pass `key_func=lambda request: ...` to limit per API key/user, or `trust_forwarded_for=True` behind a proxy you control
- `CompressionMiddleware`: prefers Brotli when accepted, falls back to gzip
- `ExceptionHandlerMiddleware`: converts common exceptions into structured JSON responses (custom handlers may be sync or async). Bodies include `request_id` and, for exceptions carrying structured details (e.g. `ValidationException(errors=[...])`), an `errors` list. Unhandled exceptions are logged with their traceback; the response only reveals details when `debug=True`
- `RequestIDMiddleware`: reuses or generates an `X-Request-ID` per request, echoes it on the response, and exposes it anywhere in the call stack
- `SecurityHeadersMiddleware`: adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cross-Origin-Resource-Policy`, and optionally HSTS / a CSP

#### Request ID / Correlation

`RequestIDMiddleware` is enabled by default in `MiddlewareStack.apply` (disable with `request_id=False`). The current ID is available from any code running inside a request:

```python
from loguru import logger
from corewishlib.middlewares import get_request_id

async def charge_order(order_id: str):
    logger.info(f"[{get_request_id()}] charging order {order_id}")
```

Well-formed incoming `X-Request-ID` headers are propagated unchanged, so correlation IDs survive across service hops. Values that are too long or contain unexpected characters are replaced with a fresh UUID (they would otherwise flow into logs and response headers).

### Resilience

#### Exponential Backoff

```python
from corewishlib.resilience import exponential_backoff

try:
    raise RuntimeError("temporary error")
except Exception as exc:
    exponential_backoff(retries=2, exception=exc, max_wait=30)
```

#### Retry Decorator

```python
from corewishlib.resilience import retry_with_backoff

@retry_with_backoff(max_retries=3, base=2, max_wait=10)
def flaky_sync():
    ...

@retry_with_backoff(max_retries=5, base=2, max_wait=60, exceptions=(ConnectionError, TimeoutError))
async def flaky_async():
    ...
```

Waits use full jitter by default (`jitter=True`): each delay is random within the exponential window, so many clients that failed together do not retry in lockstep. Narrow `exceptions` to transient failures and only retry idempotent operations.

#### Circuit Breaker Policy

`CircuitBreakerPolicy` is the classic three-state breaker (closed → open → half-open), usable as a decorator on sync or async functions. After `failure_threshold` consecutive failures it fails fast with `CircuitOpenError` instead of calling the dependency; after `recovery_timeout` seconds one trial call decides whether it closes again.

```python
from corewishlib.resilience import CircuitBreakerPolicy, CircuitOpenError, with_timeout

payments = CircuitBreakerPolicy(name="payments", failure_threshold=5, recovery_timeout=30)

@payments
@with_timeout(3)                 # cancel calls slower than 3 seconds
async def charge(order_id: str) -> dict:
    return await payment_api.charge(order_id)

try:
    await charge("42")
except CircuitOpenError as exc:
    ...  # fail fast / fallback; exc.retry_after tells when a retry makes sense
```

#### Connection Health Checker

`CircuitBreaker` (the original class) keeps one connection healthy by reconnecting on demand:

```python
from corewishlib.resilience import CircuitBreaker

def connect():
    return create_connection()

def is_healthy(conn):
    return conn.ping()

breaker = CircuitBreaker(
    connect_fn=connect,
    health_check_fn=is_healthy,
    max_retries=3,
    cooldown=5,
)

connection = breaker.ensure_healthy()
breaker.reset()
```

#### Retry Queue

```python
from corewishlib.resilience import RetryQueue

queue = RetryQueue(max_queue_size=1000, retry_intervals=[10, 30, 60], check_interval=5)

queue.add("user.created", {"user_id": "123"}, max_retries=3)

def republish(key, payload):
    print("retry", key, payload)

queue.process(republish)
print(queue.size)
```

### Crypto

Install `corewishlib[crypto]`.

```python
from corewishlib.crypto import AESGCMCipher

cipher = AESGCMCipher("very-secret-passphrase")

token = cipher.encrypt("sensitive text")
plaintext = cipher.decrypt(token)          # raises ValueError if the token was modified

# Optionally bind a ciphertext to its context (not secret, but must match on decrypt):
token = cipher.encrypt("4111-1111", associated_data="user:42")
cipher.decrypt(token, associated_data="user:42")
```

Implementation notes:

- `AESGCMCipher` is AES-256-GCM: authenticated encryption, so tampered or truncated ciphertext is rejected. Use it for new data
- token format: `base64(nonce[12] + tag[16] + ciphertext)`, with a fresh random nonce per call
- the provided key string is hashed with SHA-256 to derive the 256-bit key
- `AESCipher` (AES-CBC, random IV prepended) is kept so existing data stays readable; CBC provides confidentiality only, so prefer GCM going forward

### Process Management

```python
import time
from corewishlib.process import ProcessManager

manager = ProcessManager()

def worker(name):
    while not manager.shutdown_event.is_set():
        print(f"{name} working")
        time.sleep(1)

manager.start_process("worker-1", target=worker, args=("worker-1",))
manager.start_process("worker-2", target=worker, args=("worker-2",), daemon=True)

print(manager.status())
print(manager.alive_count())

manager.shutdown_all(timeout=5)
```

`ProcessManager` provides:

- `start_process()`
- `stop_process()`
- `shutdown_all()`
- `alive_count()`
- `status()`
- shared `shutdown_event`

### Health Tracking

```python
from corewishlib.process import HealthTracker

tracker = HealthTracker()
tracker.set_initializing("database")
tracker.set_healthy("redis")
tracker.set_unhealthy("rabbitmq", "connection refused")

print(tracker.is_healthy("redis"))
print(tracker.is_healthy())
print(tracker.summary())
```

### Profiling

```python
from corewishlib.profiler import SimpleProfiler, profile_function, profile_request

@profile_function(track_memory=True)
def build_index():
    return [i * i for i in range(10000)]

@profile_function(name="custom-task")
async def async_job():
    ...

with SimpleProfiler("load-data", track_memory=True):
    build_index()
```

`profile_request` is just a convenience wrapper that labels the function name with `request:...`.

### Auto-Routing

Install `corewishlib[fastapi]`.

```python
from fastapi import FastAPI, APIRouter
from corewishlib.routing import register_routes, register_websockets

app = FastAPI()

register_routes(app, "myapp.api.routes", prefix="/api/v1", tags=["api"])
register_websockets(app, "myapp.api.websockets")
```

Route package convention:

```python
# myapp/api/routes/users.py
from fastapi import APIRouter

router = APIRouter()

@router.get("/users")
def list_users():
    return {"items": []}
```

Websocket package convention:

```python
# myapp/api/websockets/chat.py
def register(app):
    @app.websocket("/ws/chat")
    async def chat_socket(ws):
        await ws.accept()
        await ws.send_text("connected")
```

### Coordinator

`BaseCoordinator` is useful for long-running workers and service processes.

```python
import asyncio
from corewishlib.coordinator import BaseCoordinator

class WorkerCoordinator(BaseCoordinator):
    async def initialize(self):
        self.counter = 0

    async def run(self):
        while self.running:
            self.counter += 1
            await asyncio.sleep(1)

    async def cleanup(self):
        print("cleanup called")

WorkerCoordinator().start()
```

Lifecycle:

1. `initialize()`
2. `run()`
3. `cleanup()`

`start()` installs `SIGINT` and `SIGTERM` handlers and runs the lifecycle with `asyncio.run()`.

### DTOs

```python
from corewishlib.dto import BaseEvent, BaseResponseDTO, MassTransitMessage

event = BaseEvent(
    event_type="user.created",
    source="user-service",
    correlation_id="req-123",
    payload={"user_id": "u1"},
)

event_dict = event.to_dict()
same_event = BaseEvent.from_dict(event_dict)

response = BaseResponseDTO.ok(message="done", data={"count": 1})
failed = BaseResponseDTO.fail(message="failed", error_code=500, error_detail="unexpected")

mt = MassTransitMessage.create(
    message={"user_id": "u1"},
    message_types=["urn:message:Contracts:UserCreated"],
    source="queue:user-service",
    destination="queue:notification-service",
)

envelope = mt.to_dict()
```

### Discovery (Consul)

Install `corewishlib[consul]`.

```python
from corewishlib.discovery import ConsulService

consul = ConsulService(host="localhost", port=8500, token=None)

addresses = consul.get_service_addresses("orders-api", passing=True)
random_address = consul.get_random_address("orders-api")

consul.kv_put("config/orders/feature_x", "enabled")
value = consul.kv_get("config/orders/feature_x")
consul.kv_delete("config/orders/feature_x")

consul.register_service(
    name="orders-api",
    service_id="orders-api-1",
    address="10.0.0.10",
    port=8080,
    tags=["api", "v1"],
    check={"http": "http://10.0.0.10:8080/health", "interval": "10s"},
)

consul.deregister_service("orders-api-1")
```

### Deduplication

```python
from corewishlib.deduplication import NotificationDeduplicator

dedup = NotificationDeduplicator(window_seconds=300)

if dedup.should_send("camera-1", "motion"):
    print("send notification")

dedup.reset("camera-1", "motion")
dedup.cleanup()
```

### Helpers

The `helpers` module contains small standalone utilities.

#### Async Helpers

```python
from corewishlib.helpers import run_async, create_task, run_coordinator

task = run_async(async_job())
another_task = create_task(async_job())
```

`run_async()` returns a scheduled task if an event loop is already running, otherwise it runs the coroutine to completion with `asyncio.run()`.

#### File Helpers

```python
from corewishlib.helpers import ensure_directory, cleanup_old_files

folder = ensure_directory("./tmp/output")
removed = cleanup_old_files(folder, max_age_seconds=3600, extensions=[".tmp", ".log"])
```

#### Web Helpers

```python
from corewishlib.helpers import download_file, download_files, download_json

path = download_file("https://example.com/report.csv", destination_folder="downloads")
paths = download_files(
    ["https://example.com/a.txt", "https://example.com/b.txt"],
    download_folder="downloads",
    overwrite=True,
)
api_data = download_json("https://example.com/api/status")
```

#### Conversion Helpers

```python
from corewishlib.helpers import str_to_float, str_to_bool, str_to_int, merge_dict, safe_get

price = str_to_float("1.234,56")
enabled = str_to_bool("yes")
count = str_to_int("42", default=0)
merged = merge_dict({"a": 1}, {"b": 2})
timeout = safe_get({"timeout": "30"}, "timeout", cast=int)
```

#### Collection Helpers

```python
from corewishlib.helpers import split_dict, key_value_list_to_dict, chunk_list, unique_list

parts = split_dict({"a": 1, "b": 2, "c": 3}, chunk_size=2)
flat = key_value_list_to_dict([{"Key": "env", "Value": "prod"}])
chunks = chunk_list([1, 2, 3, 4, 5], chunk_size=2)
unique = unique_list(["a", "b", "a", "c"])
users = unique_list(
    [{"id": 1, "name": "A"}, {"id": 1, "name": "B"}, {"id": 2, "name": "C"}],
    key=lambda item: item["id"],
)
```

#### Network Helpers

```python
from corewishlib.helpers import get_local_ip, extract_ip_from_url, get_hostname, get_mac_address

local_ip = get_local_ip()
ip = extract_ip_from_url("http://10.0.0.7:8080")
hostname = get_hostname()
mac = get_mac_address()
```

#### Signal Helpers

```python
from corewishlib.helpers import define_signal_handlers

def on_shutdown(signum, frame):
    print("shutdown", signum)

define_signal_handlers(on_shutdown)
```

#### FPS Counter

```python
from corewishlib.helpers import FPSCounter

fps = FPSCounter(interval=10, label="Inference")

for _ in range(1000):
    result = fps.tick()
    if result is not None:
        frames, avg = result
        print(frames, avg)
```

### Utils

```python
from corewishlib.utils import utc_now, utc_now_iso, utc_now_naive, utc_timestamp

print(utc_now())        # timezone-aware UTC datetime
print(utc_now_naive())  # naive UTC datetime — for DateTime columns without timezone
print(utc_now_iso())
print(utc_timestamp())
```

### Enums

```python
from corewishlib.enums import StatusCode, ComponentStatus, ComponentErrorType

print(StatusCode.OK.value)
print(ComponentStatus.Working)

worst = ComponentErrorType.find_most_significant([
    ComponentErrorType.NoError,
    ComponentErrorType.ConnectionError,
    ComponentErrorType.ProcessingError,
])
```

### Cache

`corewishlib.cache` provides a Redis-backed and in-memory cache with a dependency-inversion boundary (`ICacheBackend`), a `@cached` function decorator, and a `CacheService` for explicit cache operations.

Install the Redis backend dependency with `corewishlib[redis]`. The in-memory backend works without any extra.

#### CacheService

```python
from corewishlib.cache import CacheService, MemoryBackend

cache = CacheService(MemoryBackend(), default_ttl=300)

await cache.set("user:1", user_data)
user = await cache.get("user:1")

# get from cache or call factory if missing
user = await cache.get_or_set("user:1", lambda: db.fetch_user("1"))

# invalidate all keys matching a pattern
await cache.invalidate("user:*")
```

#### @cached decorator

```python
from corewishlib.cache import cached, MemoryBackend

backend = MemoryBackend()

@cached(backend=backend, ttl=60)
async def get_product(product_id: str) -> dict:
    return await db.fetch_product(product_id)

await get_product("42")               # miss -> runs the function
await get_product("42")               # hit
await get_product.invalidate("42")    # drop exactly that entry
await get_product.invalidate_all()    # drop every entry of this function
```

Notes:

- concurrent calls for the same key wait for the first one instead of all hitting the database (stampede protection, per process)
- keys look like `cwl:<module>.<qualname>:<args-hash>`; on methods `self` is ignored, so instances share entries
- `None` results are not cached
- `MemoryBackend(max_size=10_000)` bounds memory by evicting the oldest entries

#### @invalidates decorator

```python
from corewishlib.cache import invalidates, MemoryBackend

backend = MemoryBackend()

@invalidates(backend=backend, pattern="cwl:myapp.products.get_product:*")
async def update_product(product_id: str, data: dict) -> None:
    await db.update_product(product_id, data)
```

#### Redis backend

```python
import redis.asyncio as aioredis
from corewishlib.cache import CacheService, RedisBackend

client = aioredis.from_url("redis://localhost:6379")
cache = CacheService(RedisBackend(client, key_prefix="myapp:"), default_ttl=600)
```

Values are pickled by default so any Python object can be cached — only do that with a Redis you trust, since whoever can write to it can run code in your service. `RedisBackend(client, serializer="json")` stores JSON instead. Pattern deletes use `SCAN` (never the blocking `KEYS`), and a Redis outage degrades to cache misses rather than errors.

---

### CQRS

`corewishlib.cqrs` provides the building blocks for command/query segregation: `Command` and `Query` marker base classes plus an async `Mediator` that routes each message to its single registered handler — the same pattern as .NET's MediatR.

No extra dependencies required.

```python
from dataclasses import dataclass

from corewishlib.cqrs import Command, Query, Mediator


@dataclass
class CreateOrderCommand(Command):
    product_id: str
    quantity: int


@dataclass
class GetOrderQuery(Query):
    order_id: str


class CreateOrderHandler:
    def __init__(self, repository):
        self._repository = repository

    async def handle(self, command: CreateOrderCommand) -> str:
        return await self._repository.add(command.product_id, command.quantity)


class GetOrderHandler:
    def __init__(self, repository):
        self._repository = repository

    async def handle(self, query: GetOrderQuery) -> dict | None:
        return await self._repository.get(query.order_id)


mediator = Mediator()
mediator.register(CreateOrderCommand, CreateOrderHandler(repo))
mediator.register(GetOrderQuery, GetOrderHandler(repo))

order_id = await mediator.send(CreateOrderCommand(product_id="p1", quantity=2))
order = await mediator.send(GetOrderQuery(order_id=order_id))
```

Behavior:

- exactly one handler per message type — `register()` raises `ValueError` on duplicates
- `send()` raises `LookupError` when no handler is registered for the message type
- a handler is any object with an async `handle(message)` method, or an async callable
- `mediator.registered_types` lists registered message types (useful for startup assertions)

#### Handler auto-discovery (like `services.AddMediatR(assembly)`)

Instead of registering handlers one by one, scan a whole package:

```python
mediator = Mediator()
mediator.register_package(
    "myapp.application",
    services={
        OrderRepository: order_repository,   # {type: instance} — the DI service map
        IEmailSender: email_sender,
    },
)
```

How discovery works:

- every module under the package is imported recursively
- each `Command`/`Query` subclass is paired with its handler by naming convention — `CreateOrderCommand` → `CreateOrderHandler` (falling back to "the single message + single handler in the module")
- handler `__init__` parameters are resolved from `services` **by type annotation** (exact type, subclass, or `isinstance` match), like constructor injection in a DI container
- parameters with defaults may be omitted from the map; unresolvable required parameters raise a clear `LookupError` at startup
- a message without a matching handler also fails loudly at startup, not at request time

The project generator uses this module for its application layer: routes build command/query messages and send them through the mediator, and all handlers are discovered automatically at startup — adding a use case requires no registration code.

#### Pipeline behaviors (like MediatR's `IPipelineBehavior<TRequest, TResponse>`)

Cross-cutting logic — logging, validation, transactions, metrics — wraps every `send()` call instead of being duplicated in every handler:

```python
from corewishlib.cqrs import PipelineBehavior, LoggingBehavior

class TimingBehavior(PipelineBehavior):
    async def handle(self, message, next_handler):
        # do work before, call next_handler() to continue the pipeline, do work after
        return await next_handler()

mediator.add_behavior(LoggingBehavior())     # built-in: logs every message + timing
mediator.add_behavior(TimingBehavior())      # your own, runs after LoggingBehavior
```

Behavior:

- the first behavior added is outermost — it runs first and sees the final result (or exception) last
- call `await next_handler()` to continue to the next behavior, or the handler once all behaviors have run; skip the call to short-circuit the pipeline
- `LoggingBehavior` is a small built-in example (loguru debug/error + timing); write your own by subclassing `PipelineBehavior`
- adding behaviors costs nothing when there are none: `send()` calls the handler directly unless at least one behavior is registered, and when behaviors exist, dispatch uses one small `__slots__` object (not one closure per behavior) to keep the per-call allocation constant regardless of chain length

See [Validation](#validation) below for `ValidationBehavior`, the FluentValidation + MediatR combo built on this mechanism.

---

### Validation

`corewishlib.validation` brings FluentValidation's fluent rule syntax to Python — `Validator`/`rule_for(...)` instead of `AbstractValidator<T>`/`RuleFor(...)` — plus a `ValidationBehavior` pipeline behavior that plugs straight into `corewishlib.cqrs.Mediator`.

No extra dependencies required.

```python
from corewishlib.validation import Validator

class CreateOrderCommandValidator(Validator):
    def __init__(self):
        super().__init__()
        self.rule_for("product_id", lambda c: c.product_id).not_empty()
        self.rule_for("quantity", lambda c: c.quantity).greater_than(0)

result = CreateOrderCommandValidator().validate(command)
if not result.is_valid:
    print(result.error_message())   # "quantity: quantity must be greater than 0"
```

Available rules: `not_none`, `not_empty`, `min_length`, `max_length`, `matches(pattern)`, `email`, `greater_than`, `less_than`, `must(predicate, message)`.

#### Wired into the mediator

`register_package()` also discovers `XxxCommandValidator`/`XxxQueryValidator` classes (same naming convention, same file as the command/handler) into `mediator.validators`. Add the behavior once and every discovered validator runs automatically:

```python
mediator.register_package("myapp.application", services={...})   # discovers handlers AND validators
mediator.add_behavior(ValidationBehavior(mediator.validators))    # raises ValidationException (422) for an invalid message
```

The exception carries every failure as `errors=[{"field": ..., "message": ...}]`, which `ExceptionHandlerMiddleware` returns in the response body.

Available rules: `not_none`, `not_empty`, `min_length`, `max_length`, `matches`, `email`, `greater_than`, `greater_than_or_equal`, `less_than`, `less_than_or_equal`, `between`, `is_in`, `must`, plus `.when(condition)` for conditional rules and `validator.validate_and_raise(instance)` (FluentValidation's `ValidateAndThrow`):

```python
self.rule_for("quantity", lambda c: c.quantity).between(1, 100)
self.rule_for("currency", lambda c: c.currency).is_in(["USD", "EUR", "TRY"])
self.rule_for("phone", lambda c: c.phone).not_empty().when(lambda c: c.express)   # only for express orders
```

Rules are declared once (typically in `__init__`) and `validate()` only replays that fixed list — a validator instance is cheap to reuse across every request, and `mediator.validators` is the same dict object `register_package()` mutated, so behavior order relative to registration doesn't matter.

---

### Mapping

`corewishlib.mapping` is a minimal AutoMapper: declare a mapping once with `create_map()` (like `CreateMap<TSource, TDest>()`), then convert instances with `map()` (like `Map<TDest>(source)`).

No extra dependencies required.

```python
from corewishlib.mapping import Mapper

mapper = Mapper()
mapper.create_map(Order, OrderDTO)  # same-named fields copied automatically
mapper.create_map(
    Order, OrderSummaryDTO,
    extra={"item_count": lambda order: len(order.items)},  # computed/renamed field
)

dto = mapper.map(order, OrderDTO)
summaries = mapper.map_many(orders, OrderSummaryDTO)
```

Behavior:

- field matching is resolved once, at `create_map()` time (dest fields intersected with source fields) — `map()` itself is just attribute copying, with no per-call reflection, so mapping a whole list of entities stays cheap
- `extra` supplies computed or renamed fields — the `.ForMember(d => d.X, opt => opt.MapFrom(...))` equivalent
- only fields the *destination* declares are ever copied, so a DTO that omits a sensitive source field (e.g. a password hash) can never leak it through the mapper
- `default_mapper` is a ready-to-use singleton (mirrors `events.default_bus`); use `Mapper()` directly for isolated mapping configurations (e.g. per-tenant)
- works with pydantic `BaseModel`, `dataclass`, or plain classes on either side

---

### Events

`corewishlib.events` is a lightweight async in-process domain event bus. It follows the Observer pattern and is designed for decoupled domain-event dispatch between application layers.

No extra dependencies required.

#### DomainEvent

```python
from dataclasses import dataclass
from corewishlib.events import DomainEvent

@dataclass
class UserRegistered(DomainEvent):
    user_id: str
    email: str

event = UserRegistered(user_id="abc", email="john@example.com")
print(event.event_id)      # auto-generated UUID
print(event.occurred_at)   # auto-set UTC datetime
print(event.event_name)    # "UserRegistered"
```

#### EventBus

```python
from corewishlib.events import EventBus

bus = EventBus()

@bus.subscribe(UserRegistered)
async def send_welcome_email(event: UserRegistered) -> None:
    await mailer.send(event.email, "Welcome!")

@bus.subscribe(UserRegistered)
async def create_audit_log(event: UserRegistered) -> None:
    await audit.log(event.user_id, "registered")

# Publish — both handlers run, errors in one do not block the other
await bus.publish(UserRegistered(user_id="abc", email="john@example.com"))

# Publish multiple events in sequence
await bus.publish_all(event1, event2, event3)
```

#### @on_event decorator (module-level default bus)

```python
from corewishlib.events import on_event, default_bus

@on_event(UserRegistered)
async def notify_warehouse(event: UserRegistered) -> None:
    await warehouse_api.notify(event.user_id)

await default_bus.publish(UserRegistered(user_id="abc", email="john@example.com"))
```

---

### Pagination

`corewishlib.pagination` provides offset-based and cursor-based pagination models and SQLAlchemy query helpers.

No extra dependencies required.

#### Offset pagination

```python
from corewishlib.pagination import PageParams, paginate_list

# In-memory list pagination
params = PageParams(page=2, page_size=10)
result = paginate_list(all_items, params)

print(result.items)        # items on page 2
print(result.total)        # total item count
print(result.total_pages)  # total pages
print(result.has_next)     # True/False
print(result.has_prev)     # True/False
```

#### SQLAlchemy offset pagination

```python
from corewishlib.pagination import OffsetPaginator, PageParams

paginator = OffsetPaginator()
result = await paginator.paginate(
    query=db.query(User).order_by(User.created_at.desc()),
    params=PageParams(page=1, page_size=20),
    count_query=db.query(func.count(User.id)),
    transform=lambda row: UserDTO.from_orm(row),
)
```

#### Cursor pagination

```python
from corewishlib.pagination import CursorPaginator, CursorParams
from myapp.models import Item

paginator = CursorPaginator(cursor_column=Item.id)
result = await paginator.paginate(
    query=db.query(Item).order_by(Item.id),
    params=CursorParams(cursor=None, page_size=20),
)

print(result.items)        # current page items
print(result.next_cursor)  # opaque base64 cursor for the next page
print(result.has_next)     # True/False
```

---

### Health

`corewishlib.health` is a pluggable deep health check system. Each `IHealthProbe` implementation checks one dependency. `HealthChecker` runs all probes concurrently and returns a structured `HealthReport`.

HTTP probes require `corewishlib[health]` for `httpx`. Database, Redis, and RabbitMQ probes use the clients you already have.

#### HealthChecker

```python
from corewishlib.health import HealthChecker, RedisProbe, HttpProbe, ProbeStatus

checker = HealthChecker()
checker.add(RedisProbe(redis_client))
checker.add(HttpProbe(name="payments-api", url="https://payments.internal/health"))

report = await checker.check_all()
print(report.status)   # "healthy" | "degraded" | "unhealthy"
print(report.to_dict())
```

#### FastAPI health endpoint

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from corewishlib.health import HealthChecker, RedisProbe, DatabaseProbe, ProbeStatus

checker = HealthChecker()
checker.add(DatabaseProbe(session_factory=SessionLocal))
checker.add(RedisProbe(redis_client))

@app.get("/health/deep")
async def deep_health():
    report = await checker.check_all()
    status_code = 200 if report.is_healthy else 503
    return JSONResponse(report.to_dict(), status_code=status_code)
```

#### Custom probe

```python
from corewishlib.health import IHealthProbe, ProbeResult, ProbeStatus

class S3Probe:
    name = "s3"

    def __init__(self, bucket_name: str):
        self._bucket = bucket_name

    async def check(self) -> ProbeResult:
        try:
            # perform a lightweight S3 head-bucket call
            await s3_client.head_bucket(Bucket=self._bucket)
            return ProbeResult(name=self.name, status=ProbeStatus.HEALTHY)
        except Exception as exc:
            return ProbeResult(name=self.name, status=ProbeStatus.UNHEALTHY, message=str(exc))

checker.add(S3Probe("my-bucket"))
```

---

### Tracing

`corewishlib.tracing` wraps OpenTelemetry to provide distributed tracing with minimal boilerplate. Requires `corewishlib[tracing]` for the OpenTelemetry SDK and OTLP exporter. The module degrades gracefully if the packages are not installed.

#### setup_tracing

Call once at application startup before the first request:

```python
from corewishlib.tracing import TracingConfig, setup_tracing

setup_tracing(TracingConfig(
    service_name="order-service",
    service_version="1.2.0",
    otlp_endpoint="http://jaeger:4317",
    enabled=True,
))
```

#### @traced decorator

```python
from corewishlib.tracing import traced

@traced(attributes={"db.system": "postgresql"})
async def fetch_order(order_id: str) -> dict:
    return await db.get_order(order_id)

# Works on sync functions too
@traced(span_name="heavy-computation")
def compute_score(data: list) -> float:
    ...
```

#### TracingMiddleware (FastAPI)

```python
from corewishlib.tracing import TracingMiddleware

app.add_middleware(TracingMiddleware, tracer_name="order-service", inject_header=True)
# Adds X-Trace-Id header to every response automatically
```

#### Disable tracing for tests

```python
setup_tracing(TracingConfig(service_name="my-svc", enabled=False))
```

---

### Kubernetes

`corewishlib.kubernetes` generates production-ready Kubernetes manifests and complete Helm charts from a single `ServiceConfig` dataclass. Requires `corewishlib[kubernetes]` for PyYAML.

#### ManifestGenerator

```python
from corewishlib.kubernetes import (
    ServiceConfig, IngressConfig, HPAConfig, ManifestGenerator
)

config = ServiceConfig(
    name="user-service",
    image="registry.example.com/user-service",
    tag="1.0.0",
    port=8080,
    replicas=2,
    namespace="production",
    env={"DATABASE_URL": "postgresql://...", "LOG_LEVEL": "INFO"},
    ingress=IngressConfig(
        enabled=True,
        host="api.example.com",
        tls_enabled=True,
        tls_secret_name="api-tls",
    ),
)

gen = ManifestGenerator(config)
manifests = gen.all()
# keys: "deployment", "service", "hpa", "ingress"

import yaml
for name, doc in manifests.items():
    print(yaml.dump(doc))
```

#### HelmChartGenerator

```python
from corewishlib.kubernetes import HelmChartGenerator, ServiceConfig

config = ServiceConfig(
    name="user-service",
    image="registry.example.com/user-service",
    tag="1.0.0",
    port=8080,
)

gen = HelmChartGenerator(config)
chart_path = gen.generate(output_dir="./charts")
# Creates: ./charts/user-service/
#   Chart.yaml
#   values.yaml
#   templates/_helpers.tpl
#   templates/deployment.yaml
#   templates/service.yaml
#   templates/hpa.yaml        (rendered when autoscaling.enabled)
#   templates/ingress.yaml    (rendered when ingress.enabled)
```

The chart is genuinely templated: everything from `ServiceConfig` is written to `values.yaml` and the templates read it from `.Values`, so one generated chart serves every environment:

```bash
helm lint ./charts/user-service
helm install user-service ./charts/user-service --namespace prod \
    --set image.tag=1.4.2 --set replicaCount=4 --set ingress.enabled=true --set ingress.host=api.example.com
```

- resources are created in the release namespace (`--namespace`); their name is the chart name unless `fullnameOverride` is set
- the selector is only `app: <name>`, so upgrading `image.tag` never touches the immutable Deployment selector
- `replicas` is omitted while the HPA is enabled, so `helm upgrade` does not fight the autoscaler
- `env` (plain values), `secretEnv` (keys read from `secretName`, default `<name>-secret`) and `configMapName` cover configuration
- `gen.generate(output_dir, chart_version="1.2.0")` sets the chart's own version; `appVersion` is the image tag

#### Resource tuning

```python
from corewishlib.kubernetes import ServiceConfig, ResourceRequirements, ProbeConfig

config = ServiceConfig(
    name="worker",
    image="registry.example.com/worker",
    tag="2.0.0",
    port=8080,
    resources=ResourceRequirements(
        cpu_request="250m", cpu_limit="1000m",
        memory_request="256Mi", memory_limit="1Gi",
    ),
    liveness_probe=ProbeConfig(path="/health", port=8080, initial_delay_seconds=30),
    readiness_probe=ProbeConfig(path="/ready", port=8080, initial_delay_seconds=10),
)
```

---

### AI: Tool Calling and Agents

`corewishlib.ai` lets a backend service expose its own functions to an LLM and run tool-calling agents, without tying application code to one provider.

| Piece | What it does |
| --- | --- |
| `@tool` / `ToolRegistry` | describe a Python function once (signature + docstring → JSON Schema) and export it to Anthropic, OpenAI-compatible, or LangChain format |
| `AnthropicChatModel` | Claude via the official `anthropic` SDK (`corewishlib[ai]`) |
| `OpenAIChatModel` | OpenAI and any OpenAI-compatible server — vLLM, Ollama, a gateway — via `base_url` (`corewishlib[ai-openai]`) |
| `Agent` | a small provider-neutral loop: call model → run requested tools → feed results back → repeat |
| `create_langgraph_agent` | the same tools as a LangGraph graph, for checkpointing, human-in-the-loop, and custom workflows (`corewishlib[langgraph]`) |
| `ScriptedChatModel` | a deterministic model for tests — no network, no API key |

#### Define tools

```python
from corewishlib.ai import ToolError, tool

@tool
async def get_order_status(order_id: str, context: dict) -> dict:
    """Look up the current status of an order.

    Args:
        order_id: The order's public id, e.g. "ORD-1042".
    """
    order = await orders.get(order_id, tenant_id=context["tenant_id"])
    if order is None:
        raise ToolError(f"No order with id {order_id}")   # sent back to the model as an error
    return {"order_id": order.id, "status": order.status}
```

- the docstring is the model's only documentation: say what the tool returns and when to use it
- a parameter named `context` is never shown to the model; it is filled from `agent.run(..., context=...)`. Use it for trusted per-request data (current user, tenant, db session) so the model can never choose whose data it reads
- type hints drive the schema: `str`/`int`/`float`/`bool`, `Optional`, `list[...]`, `Literal`, `Enum`, and pydantic models are supported
- sync functions work too (they run in a worker thread); `@tool(timeout=10)` bounds a slow call
- any exception becomes an error result the model can read; the agent loop keeps going

#### Run an agent

```python
from corewishlib.ai import Agent, AnthropicChatModel

agent = Agent(
    model=AnthropicChatModel(),                  # claude-opus-5-5; reads ANTHROPIC_API_KEY
    tools=[get_order_status],
    system_prompt="You are a support assistant for an online shop.",
    max_iterations=10,                            # safety net against endless tool loops
)

result = await agent.run("Where is order ORD-1042?", context={"tenant_id": "t1"})

result.output            # final answer text
result.completed         # False if cut off / refused / hit max_iterations (see result.stop_reason)
result.tool_executions   # audit trail: name, arguments, result, is_error
result.usage             # input/output tokens across all model calls

# Multi-turn: pass the previous messages back in
follow_up = await agent.run("When will it arrive?", messages=result.messages, context={"tenant_id": "t1"})
```

An `Agent` keeps no conversation state, so one instance can serve concurrent requests. Tool calls requested in the same turn run concurrently. When OpenTelemetry is configured, each run and each tool call gets a span.

#### Choose a model

```python
from corewishlib.ai import AnthropicChatModel, OpenAIChatModel

AnthropicChatModel()                                         # Claude Opus 5.5 (default)
AnthropicChatModel("claude-sonnet-5-5", effort="low")        # cheaper/faster; effort tunes thinking depth
OpenAIChatModel("<model-name>")                              # api.openai.com, reads OPENAI_API_KEY
OpenAIChatModel("<served-model>", base_url="http://vllm:8000/v1", api_key="not-needed")   # self-hosted
```

`AnthropicChatModel` notes: thinking stays at the model default and is replayed correctly across tool calls; on models that support it, a request declined by a safety classifier is retried on Anthropic's recommended fallback model automatically (`refusal_fallback=False` opts out — a turn that is still declined returns `stop_reason == "refusal"`); the SDK already retries rate limits and 5xx. To add another provider, implement the one-method `ChatModel` protocol.

#### LangGraph agents

```python
from langchain_anthropic import ChatAnthropic            # any LangChain chat model
from langgraph.checkpoint.memory import MemorySaver
from corewishlib.ai import create_langgraph_agent, run_langgraph_agent

graph = create_langgraph_agent(
    ChatAnthropic(model="claude-opus-5-5"),
    tools=[get_order_status],                           # the same @tool functions
    system_prompt="You are a support assistant.",
    checkpointer=MemorySaver(),                          # remembers each conversation thread
    context={"tenant_id": "t1"},
)

answer = await run_langgraph_agent(graph, "Where is ORD-1042?", thread_id="user-42")
```

The result is a normal compiled LangGraph graph (`ainvoke`, `astream`, `get_state`, usable as a node in a larger graph). `to_langchain_tools(tools)` converts tools on their own if you build the graph yourself.

#### Testing agents

```python
from corewishlib.ai import Agent, ScriptedChatModel, ToolCall

model = ScriptedChatModel([
    ToolCall(id="1", name="get_order_status", arguments={"order_id": "ORD-1042"}),   # turn 1: model asks for a tool
    "Your order has shipped.",                                                           # turn 2: final answer
])
result = await Agent(model, tools=[get_order_status]).run("Where is ORD-1042?", context={"tenant_id": "t1"})
assert result.tool_executions[0].name == "get_order_status"
```

The real tools run; only the model is scripted. In a generated project, `corewishlib-api create my_service --ai` wires all of this into a CQRS use case and endpoint.

---

## Optional Dependency Map

| Module | Extra |
| --- | --- |
| `config`, `exceptions`, `helpers`, `utils`, `enums`, `deduplication`, `process`, `profiler`, `coordinator` | core install |
| `project_generator` | core install |
| `cache` (MemoryBackend), `cqrs`, `validation`, `mapping`, `events`, `pagination` | core install |
| `auth` | `auth` |
| `responses`, `middlewares`, `routing` | `fastapi` |
| `tracing.TracingMiddleware` | `fastapi` |
| `database` | `database` or `postgres` |
| `database` async helpers (`AsyncRepositoryBase`, `UnitOfWork`) | `database-async` + an async driver |
| database migration helpers | `migrations` |
| PostgreSQL driver support | `postgres` |
| `messaging.rabbitmq` | `rabbitmq` |
| `messaging.redis` | `redis` |
| `cache` (RedisBackend) | `redis` |
| `storage.MinioService`, `storage.MinioSyncService` | `minio` |
| `storage.VectorDBService`, `storage.MilvusVectorDBService` | `vectordb` |
| `storage.WeaviateVectorDBService` | `weaviate` or `vectordb` |
| OpenSearch logging | `opensearch` |
| AES crypto | `crypto` |
| Consul discovery | `consul` |
| Brotli response compression | `compression` |
| `tracing` (OTLP exporter + SDK) | `tracing` |
| `kubernetes` (Helm chart generator) | `kubernetes` |
| `health.HttpProbe` | `health` |
| `ai` tools, `Agent`, `ScriptedChatModel` | core install |
| `ai.AnthropicChatModel` | `ai` |
| `ai.OpenAIChatModel` | `ai-openai` |
| `ai.create_langgraph_agent` | `langgraph` + your provider's LangChain package |

## Practical Notes

- Some modules import optional dependencies at import time. If a dependency is missing, install the matching extra before importing that module.
- The root package intentionally exports only a small subset of the library. Most functionality lives in submodules.
- `MinioService` and `VectorDBService` expose async methods, but both wrap underlying blocking SDK calls in different ways. They are designed for application convenience rather than extreme throughput tuning.
- `RetryQueue` and `RateLimitMiddleware` are in-memory implementations. They are simple and useful, but not distributed/shared across processes.
- `SettingsLoader` is JSON-only. Pass `env_prefix="APP_"` to let environment variables override file values in `get()` (`get("database.host")` checks `APP_DATABASE__HOST` first).
- `PasswordHasher` defaults to 600,000 PBKDF2 iterations (OWASP guidance). Older hashes still verify; `needs_rehash()` flags them for upgrade at next login.
- `JWTManager` rejects tokens without `exp`, and `extra_claims` can add claims but never override registered ones such as `sub` or `token_type`.
- `HealthChecker(timeout=5)` bounds every probe, so a hung dependency cannot hang the health endpoint. Sync database/RabbitMQ probes run in a worker thread.
- `EventBus` handlers registered for a base class also receive subclasses (subscribe to `DomainEvent` to observe everything); sync handlers are accepted.
- `kubernetes`: Deployment/Service selectors use only `app: <name>`; the image tag is a pod label (`version`), so upgrading the tag never breaks the immutable selector.
- `BaseCoordinator.start()` re-raises a failure from `initialize()`/`run()` after cleanup (non-zero exit for the orchestrator), and `stop()` / `wait_for_stop()` support event-driven run loops.
- `RepositoryBase.delete()` performs a real delete. If you want soft delete behavior, call the model's `soft_delete()` and commit, or extend the repository for your own policy.

## Development

```bash
pip install -e ".[fastapi,auth,database,database-async,crypto,redis,dev]" fakeredis
pytest                 # unit tests; no external services needed
ruff check corewishlib tests
```

Tests for optional integrations skip themselves when the matching extra is not installed. See [CHANGELOG.md](CHANGELOG.md) for release history.

## Requirements

- Python 3.9+ (3.10+ for the `ai` and `langgraph` extras)
- Optional dependencies according to the modules you use

## License

MIT License. See [LICENSE](LICENSE).
