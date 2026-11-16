"""Template definitions for the corewishlib project generator.

Every file of the generated project is defined exactly once: static files as
plain strings, feature-dependent files through small ``_render_*`` functions.
``get_templates()`` assembles the final ``{relative_path: content}`` mapping
based on the feature flags passed by the CLI.

Placeholders replaced by the generator:
    __PROJECT_NAME__   - project directory / distribution name
    __PACKAGE_NAME__   - importable python package name
    __SERVICE_NAME__   - human-readable service title
    __TEMPLATE_VARIANT__ - preset name used during generation
"""

from textwrap import dedent

COREWISHLIB_TEMPLATE_VERSION = "4.0.0"


# ---------------------------------------------------------------------------
# Configuration files (.env.example / settings.py / pyproject.toml)
# ---------------------------------------------------------------------------

def _render_env_example(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool,
    include_ai: bool = False,
) -> str:
    """Documented .env template mirroring the Settings class."""
    lines = [
        "# --- Application ---",
        "APP_NAME=__SERVICE_NAME__",
        "APP_VERSION=0.1.0",
        "DEBUG=true",
        "HOST=0.0.0.0",
        "PORT=8000",
        "API_PREFIX=/api/v1",
        "LOG_LEVEL=INFO",
        "LOG_DIR=logs",
        "# Comma-separated list of allowed origins, or * for any origin.",
        "CORS_ORIGINS=*",
        "RATE_LIMIT_RPM=120",
    ]
    if include_persistence:
        lines += [
            "",
            "# --- Database ---",
            "DATABASE_URL=sqlite:///./__PACKAGE_NAME__.db",
        ]
    if include_auth:
        lines += [
            "",
            "# --- Auth / JWT ---",
            "# Change the secret before deploying anywhere shared.",
            "AUTH_JWT_SECRET_KEY=change-this-development-only-secret-0123456789",
            "AUTH_JWT_ALGORITHM=HS256",
            "AUTH_ACCESS_TOKEN_EXPIRE_MINUTES=30",
            "AUTH_REFRESH_TOKEN_EXPIRE_DAYS=7",
            "AUTH_JWT_ISSUER=__PACKAGE_NAME__",
            "AUTH_JWT_AUDIENCE=__PACKAGE_NAME__-clients",
            "DEFAULT_ADMIN_EMAIL=admin@example.com",
            "DEFAULT_ADMIN_PASSWORD=ChangeMe123!",
            "REDIS_REFRESH_SESSION_PREFIX=refresh_session:",
        ]
    if include_opensearch:
        lines += [
            "",
            "# --- OpenSearch log shipping (optional) ---",
            "ENABLE_OPENSEARCH=false",
            "OPENSEARCH_URL=https://localhost:9200",
            "OPENSEARCH_USERNAME=admin",
            "OPENSEARCH_PASSWORD=admin",
            "OPENSEARCH_INDEX_PREFIX=__PACKAGE_NAME__-logs",
            "OPENSEARCH_APPLICATION_NAME=__PACKAGE_NAME__",
            "OPENSEARCH_VERIFY_SSL=false",
        ]
    if include_redis:
        lines += [
            "",
            "# --- Redis (optional) ---",
            "ENABLE_REDIS=false",
            "# Format: host:port[,host:port...],serviceName=<master>[,password=<secret>]",
            "REDIS_SENTINEL_CONNECTION=127.0.0.1:26379,serviceName=mymaster",
        ]
    if include_rabbitmq:
        lines += [
            "",
            "# --- RabbitMQ (optional) ---",
            "ENABLE_RABBITMQ=false",
            "RABBITMQ_HOST=localhost",
            "RABBITMQ_PORT=5672",
            "RABBITMQ_USERNAME=guest",
            "RABBITMQ_PASSWORD=guest",
            "RABBITMQ_VHOST=/",
        ]
    if include_minio:
        lines += [
            "",
            "# --- MinIO object storage (optional) ---",
            "ENABLE_MINIO=false",
            "MINIO_HOST=localhost",
            "MINIO_PORT=9000",
            "MINIO_ACCESS_KEY=minioadmin",
            "MINIO_SECRET_KEY=minioadmin",
            "MINIO_BUCKET_NAME=uploads",
            "MINIO_SECURE=false",
        ]
    if include_vectordb:
        lines += [
            "",
            "# --- Vector database (optional, milvus or weaviate) ---",
            "ENABLE_VECTOR_DB=false",
            "VECTOR_DB_BACKEND=milvus",
            "VECTOR_DB_COLLECTION_NAME=sample_items",
            "VECTOR_DB_DIMENSION=4",
            "MILVUS_HOST=localhost",
            "MILVUS_PORT=19530",
            "MILVUS_USER=",
            "MILVUS_PASSWORD=",
            "WEAVIATE_HTTP_HOST=localhost",
            "WEAVIATE_HTTP_PORT=8080",
            "WEAVIATE_HTTP_SECURE=false",
            "WEAVIATE_GRPC_HOST=localhost",
            "WEAVIATE_GRPC_PORT=50051",
            "WEAVIATE_GRPC_SECURE=false",
            "WEAVIATE_API_KEY=",
        ]
    if include_consul:
        lines += [
            "",
            "# --- Consul service discovery (optional) ---",
            "ENABLE_CONSUL=false",
            "CONSUL_HOST=localhost",
            "CONSUL_PORT=8500",
            "CONSUL_TOKEN=",
        ]
    if include_tracing:
        lines += [
            "",
            "# --- OpenTelemetry tracing (optional) ---",
            "ENABLE_TRACING=false",
            "OTLP_ENDPOINT=http://jaeger:4317",
        ]
    if include_ai:
        lines += [
            "",
            "# --- AI assistant agent (optional, corewishlib.ai) ---",
            "ENABLE_AI=false",
            "# anthropic (Claude) or openai (OpenAI and any OpenAI-compatible server, e.g. vLLM/Ollama)",
            "AI_PROVIDER=anthropic",
            "# Model served by the chosen provider.",
            "AI_MODEL=claude-opus-5-5",
            "# Leave empty to use the provider SDK's own lookup (ANTHROPIC_API_KEY / OPENAI_API_KEY).",
            "AI_API_KEY=",
            "# Only for AI_PROVIDER=openai with a self-hosted/compatible endpoint, e.g. http://vllm:8000/v1",
            "AI_BASE_URL=",
            "# Upper bound on model calls per question (stops runaway tool loops).",
            "AI_MAX_ITERATIONS=8",
        ]
    return "\n".join(lines) + "\n"


def _render_settings(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool,
    include_ai: bool = False,
) -> str:
    """Typed pydantic-settings class matching .env.example."""
    lines = [
        '"""Application settings loaded from environment variables and `.env`.',
        "",
        "Powered by pydantic-settings: every field can be overridden with an",
        "environment variable of the same name.",
        '"""',
        "",
        "from pydantic_settings import BaseSettings, SettingsConfigDict",
        "",
        "",
        "class Settings(BaseSettings):",
        '    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")',
        "",
        "    # --- Application ---",
        '    APP_NAME: str = "__SERVICE_NAME__"',
        '    APP_VERSION: str = "0.1.0"',
        "    DEBUG: bool = True",
        '    HOST: str = "0.0.0.0"',
        "    PORT: int = 8000",
        '    API_PREFIX: str = "/api/v1"',
        '    LOG_LEVEL: str = "INFO"',
        '    LOG_DIR: str = "logs"',
        '    CORS_ORIGINS: str = "*"',
        "    RATE_LIMIT_RPM: int = 120",
    ]
    if include_persistence:
        lines += [
            "",
            "    # --- Database ---",
            '    DATABASE_URL: str = "sqlite:///./__PACKAGE_NAME__.db"',
        ]
    if include_auth:
        lines += [
            "",
            "    # --- Auth / JWT ---",
            '    AUTH_JWT_SECRET_KEY: str = "change-this-development-only-secret-0123456789"',
            '    AUTH_JWT_ALGORITHM: str = "HS256"',
            "    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30",
            "    AUTH_REFRESH_TOKEN_EXPIRE_DAYS: int = 7",
            '    AUTH_JWT_ISSUER: str = "__PACKAGE_NAME__"',
            '    AUTH_JWT_AUDIENCE: str = "__PACKAGE_NAME__-clients"',
            '    DEFAULT_ADMIN_EMAIL: str = "admin@example.com"',
            '    DEFAULT_ADMIN_PASSWORD: str = "ChangeMe123!"',
            '    REDIS_REFRESH_SESSION_PREFIX: str = "refresh_session:"',
        ]
    if include_opensearch:
        lines += [
            "",
            "    # --- OpenSearch log shipping ---",
            "    ENABLE_OPENSEARCH: bool = False",
            '    OPENSEARCH_URL: str = "https://localhost:9200"',
            '    OPENSEARCH_USERNAME: str = "admin"',
            '    OPENSEARCH_PASSWORD: str = "admin"',
            '    OPENSEARCH_INDEX_PREFIX: str = "__PACKAGE_NAME__-logs"',
            '    OPENSEARCH_APPLICATION_NAME: str = "__PACKAGE_NAME__"',
            "    OPENSEARCH_VERIFY_SSL: bool = False",
        ]
    if include_redis:
        lines += [
            "",
            "    # --- Redis ---",
            "    ENABLE_REDIS: bool = False",
            '    REDIS_SENTINEL_CONNECTION: str = ""',
        ]
    if include_rabbitmq:
        lines += [
            "",
            "    # --- RabbitMQ ---",
            "    ENABLE_RABBITMQ: bool = False",
            '    RABBITMQ_HOST: str = "localhost"',
            "    RABBITMQ_PORT: int = 5672",
            '    RABBITMQ_USERNAME: str = "guest"',
            '    RABBITMQ_PASSWORD: str = "guest"',
            '    RABBITMQ_VHOST: str = "/"',
        ]
    if include_minio:
        lines += [
            "",
            "    # --- MinIO ---",
            "    ENABLE_MINIO: bool = False",
            '    MINIO_HOST: str = "localhost"',
            "    MINIO_PORT: int = 9000",
            '    MINIO_ACCESS_KEY: str = "minioadmin"',
            '    MINIO_SECRET_KEY: str = "minioadmin"',
            '    MINIO_BUCKET_NAME: str = "uploads"',
            "    MINIO_SECURE: bool = False",
        ]
    if include_vectordb:
        lines += [
            "",
            "    # --- Vector database (milvus or weaviate) ---",
            "    ENABLE_VECTOR_DB: bool = False",
            '    VECTOR_DB_BACKEND: str = "milvus"',
            '    VECTOR_DB_COLLECTION_NAME: str = "sample_items"',
            "    VECTOR_DB_DIMENSION: int = 4",
            '    MILVUS_HOST: str = "localhost"',
            "    MILVUS_PORT: int = 19530",
            '    MILVUS_USER: str = ""',
            '    MILVUS_PASSWORD: str = ""',
            '    WEAVIATE_HTTP_HOST: str = "localhost"',
            "    WEAVIATE_HTTP_PORT: int = 8080",
            "    WEAVIATE_HTTP_SECURE: bool = False",
            '    WEAVIATE_GRPC_HOST: str = "localhost"',
            "    WEAVIATE_GRPC_PORT: int = 50051",
            "    WEAVIATE_GRPC_SECURE: bool = False",
            '    WEAVIATE_API_KEY: str = ""',
        ]
    if include_consul:
        lines += [
            "",
            "    # --- Consul ---",
            "    ENABLE_CONSUL: bool = False",
            '    CONSUL_HOST: str = "localhost"',
            "    CONSUL_PORT: int = 8500",
            '    CONSUL_TOKEN: str = ""',
        ]
    if include_tracing:
        lines += [
            "",
            "    # --- OpenTelemetry tracing ---",
            "    ENABLE_TRACING: bool = False",
            '    OTLP_ENDPOINT: str = "http://jaeger:4317"',
        ]
    if include_ai:
        lines += [
            "",
            "    # --- AI assistant agent ---",
            "    ENABLE_AI: bool = False",
            '    AI_PROVIDER: str = "anthropic"  # anthropic | openai (any OpenAI-compatible server)',
            '    AI_MODEL: str = "claude-opus-5-5"',
            '    AI_API_KEY: str = ""  # empty -> the provider SDK reads its own env var',
            '    AI_BASE_URL: str = ""  # OpenAI-compatible endpoint (vLLM, Ollama, gateway)',
            "    AI_MAX_ITERATIONS: int = 8",
        ]
    lines += [
        "",
        "    @property",
        "    def cors_origins(self) -> list[str]:",
        '        """CORS_ORIGINS parsed into the list shape FastAPI expects."""',
        '        if self.CORS_ORIGINS.strip() == "*":',
        '            return ["*"]',
        '        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]',
        "",
        "",
        "settings = Settings()",
    ]
    return "\n".join(lines) + "\n"


def _render_pyproject(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool,
    include_ai: bool = False,
) -> str:
    """Project metadata with only the corewishlib extras the scaffold uses."""
    dependencies = [
        '"fastapi",',
        '"uvicorn[standard]",',
        '"pydantic>=2.0",',
        '"pydantic-settings>=2.0",',
        '"loguru",',
    ]
    if include_auth:
        dependencies.append('"email-validator",')
    if include_persistence:
        dependencies += [
            '"sqlalchemy>=2.0",',
            '"alembic>=1.13.0",',
        ]
    corewishlib_extras = ["fastapi"]
    if include_auth:
        corewishlib_extras.append("auth")
    if include_persistence:
        corewishlib_extras += ["database", "migrations"]
    if include_redis:
        corewishlib_extras.append("redis")
    if include_rabbitmq:
        corewishlib_extras.append("rabbitmq")
    if include_minio:
        corewishlib_extras.append("minio")
    if include_vectordb:
        corewishlib_extras.append("vectordb")
    if include_consul:
        corewishlib_extras.append("consul")
    if include_opensearch:
        corewishlib_extras.append("opensearch")
    if include_tracing:
        corewishlib_extras.append("tracing")
    if include_ai:
        # Both provider SDKs, so switching AI_PROVIDER only needs a .env change.
        corewishlib_extras += ["ai", "ai-openai"]
    dependencies.append(f'"corewishlib[{",".join(corewishlib_extras)}]>={COREWISHLIB_TEMPLATE_VERSION}",')
    dependency_block = "\n            ".join(dependencies)

    return dedent(f"""\
        [build-system]
        requires = ["setuptools>=69", "wheel"]
        build-backend = "setuptools.build_meta"

        [project]
        name = "__PROJECT_NAME__"
        version = "0.1.0"
        description = "Generated FastAPI microservice template powered by corewishlib"
        readme = "README.md"
        requires-python = ">=3.10"
        dependencies = [
            {dependency_block}
        ]

        [project.optional-dependencies]
        # Install with: pip install -e .[dev]
        dev = [
            "pytest",
            "httpx",
            "ruff",
        ]

        [tool.setuptools.packages.find]
        where = ["src"]

        [tool.setuptools.package-dir]
        "" = "src"

        [tool.pytest.ini_options]
        testpaths = ["tests"]

        [tool.ruff]
        line-length = 140
        src = ["src", "tests"]

        [tool.ruff.lint]
        # E/F: pycodestyle + pyflakes, I: import sorting, B: bugbear, UP: pyupgrade
        select = ["E", "F", "I", "B", "UP"]

        [tool.ruff.lint.flake8-bugbear]
        # FastAPI's dependency markers are meant to be used as argument defaults.
        extend-immutable-calls = ["fastapi.Depends", "fastapi.Query", "fastapi.Header", "fastapi.Body"]

        [tool.ruff.lint.isort]
        # Import blocks: stdlib, third-party, corewishlib, then this project.
        combine-as-imports = true
        section-order = ["future", "standard-library", "third-party", "corewishlib", "first-party", "local-folder"]

        [tool.ruff.lint.isort.sections]
        corewishlib = ["corewishlib"]

        [tool.ruff.lint.per-file-ignores]
        # conftest sets environment variables before application imports on purpose.
        "tests/conftest.py" = ["E402"]
    """)


# ---------------------------------------------------------------------------
# Generated project README
# ---------------------------------------------------------------------------

def _render_readme(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool,
    include_docker: bool,
    include_devcontainer: bool,
    include_ai: bool = False,
) -> str:
    """Feature-aware README describing what the scaffold contains and how to run it."""
    integrations = []
    if include_redis:
        integrations.append("Redis")
    if include_rabbitmq:
        integrations.append("RabbitMQ")
    if include_minio:
        integrations.append("MinIO")
    if include_vectordb:
        integrations.append("vector DB (Milvus/Weaviate)")
    if include_consul:
        integrations.append("Consul")
    if include_opensearch:
        integrations.append("OpenSearch log shipping")
    if include_tracing:
        integrations.append("OpenTelemetry tracing")
    if include_ai:
        integrations.append("AI assistant agent with tool calling")

    included = [
        "- CQRS application layer grouped per entity (`application/<entity>/commands|queries`),"
        " one handler per use case, dispatched through `corewishlib.cqrs.Mediator`",
        "- full CRUD example use cases for `SampleItem` (create, get, list, update, delete)",
        "- .NET-style service ports: `IEmailSender` interface in `application/common`,"
        " console adapter in `infrastructure/services`, wired in the container",
        "- pipeline behaviors (MediatR-style): `LoggingBehavior` times every command/query,"
        " `ValidationBehavior` rejects invalid ones before their handler runs",
        "- FluentValidation-style command validators (`corewishlib.validation`), discovered"
        " automatically alongside their command",
        "- AutoMapper-style entity->DTO mapping (`corewishlib.mapping`), including one"
        " computed-field example",
    ]
    if include_auth:
        included += [
            "- JWT auth with register, login, refresh, logout, and current-user endpoints",
            "- persisted refresh sessions (revocable) — access tokens stay stateless"
            if include_persistence else
            "- in-memory users and refresh sessions (development storage)",
            "- role-based authorization helpers: `authorized(...)` and `authorize_route(...)`",
        ]
    included += [
        "- sample `SampleItem` feature slice across all four layers",
        "- `corewishlib` middleware stack (request-id, health, logging, errors, CORS, rate limit, compression)",
        "- automatic route and websocket registration",
        "- pytest suite with an isolated test client",
    ]
    if include_persistence:
        included += [
            "- SQLAlchemy 2.0 models and repositories",
            "- Alembic migrations plus a seeding command",
        ]
    else:
        included.append("- in-memory repositories, no database required")
    if integrations:
        included.append(f"- optional integration bootstrap: {', '.join(integrations)}")

    tree = [
        "```text",
        "__PROJECT_NAME__/",
        "├── main.py                  # uvicorn entry point",
        "├── pyproject.toml           # dependencies + ruff/pytest configuration",
        "├── .env.example             # documented configuration template",
    ]
    if include_persistence:
        tree += [
            "├── alembic/                 # database migrations",
            "├── scripts/manage_db.py     # migrate/seed helper CLI",
        ]
    tree += [
        "├── tests/                   # API smoke tests (pytest)",
        "└── src/__PACKAGE_NAME__/",
        "    ├── api/",
        "    │   ├── routes/          # one folder per feature, ONE FILE PER ENDPOINT",
        "    │   │   ├── sample_item/ #   create / update / delete / get / list",
    ]
    if include_auth:
        tree.append("    │   │   ├── user/        #   register / login / refresh / logout / me")
    tree += [
        "    │   │   └── system/      #   service info" + (" / admin-only demo" if include_auth else ""),
        "    │   ├── dependencies/    # auth + authorization guards",
        "    │   └── websockets/      # websocket endpoints",
        "    ├── application/         # one folder per entity (feature slice)",
        "    │   ├── common/          # service ports (interfaces) — like .NET Application/Common/Interfaces",
        "    │   ├── sample_item/",
        "    │   │   ├── commands/    # write side: create / update / delete (one file per use case)",
        "    │   │   ├── queries/     # read side: get / list (one file per use case)",
        "    │   │   └── dto.py       # request/response models + entity->DTO mapper",
    ]
    if include_auth:
        tree += [
            "    │   └── user/",
            "    │       ├── commands/    # register, login, refresh, logout",
            "    │       ├── queries/     # current-user lookup",
            "    │       ├── dto.py",
            "    │       └── token_issuer.py  # shared by login + refresh handlers",
        ]
    tree += [
        "    ├── domain/              # entities + repository contracts (framework-free)",
        "    └── infrastructure/      # settings, database, logging, integrations, container",
        "```",
    ]

    quick_start = [
        "python -m venv .venv",
        ".venv\\Scripts\\activate      # Windows",
        "# source .venv/bin/activate  # Linux / macOS",
        "python -m pip install -e .[dev]",
        "copy .env.example .env       # cp on Linux / macOS",
    ]
    if include_persistence:
        quick_start += [
            "python scripts/manage_db.py upgrade",
            "python scripts/manage_db.py seed",
        ]
    quick_start.append("uvicorn main:app --reload")

    sections = [
        "# __SERVICE_NAME__",
        "",
        "Backend service generated with [`corewishlib-api`](https://github.com/ErdalNayir/corewishlib)"
        " — a development-ready FastAPI scaffold organised as an onion architecture.",
        "",
        f"- Template variant: `__TEMPLATE_VARIANT__` (corewishlib {COREWISHLIB_TEMPLATE_VERSION})",
        "",
        "## Project Structure",
        "",
        *tree,
        "",
        "## Architecture (Onion + CQRS)",
        "",
        "The dependency rule points inward — outer layers may import inner layers, never the reverse:",
        "",
        "- `domain`: pure entities and repository contracts. No FastAPI, no SQLAlchemy.",
        "- `application`: one folder per entity (e.g. `sample_item/`, `user/`). Inside each,",
        "  `commands/` change state and `queries/` only read — one message class plus one",
        "  handler per use case. Depends only on `domain`.",
        "- `infrastructure`: implementations of the domain contracts (database, integrations, config, logging).",
        "- `api`: HTTP layer — one route file per endpoint, grouped in a folder per feature.",
        "  Each file owns a single `APIRouter` + endpoint and only builds command/query messages.",
        "",
        "Every request follows the same path:",
        "",
        "```text",
        "route -> Command/Query -> Mediator.send() -> Handler -> Repository (domain contract)",
        "                                                          -> SQLAlchemy / in-memory (infrastructure)",
        "```",
        "",
        "Handlers are **discovered automatically at startup** (like .NET MediatR's assembly",
        "scanning): `Mediator.register_package()` walks the `application/` package, pairs every",
        "`XxxCommand`/`XxxQuery` with its `XxxHandler` from the same file, and injects handler",
        "constructor dependencies **by type** from the service map declared once in",
        "`infrastructure/bootstrap/container.py`. Routes reach the mediator via",
        "`request.app.state.container.mediator`.",
        "",
        "### Adding a new use case",
        "",
        "1. Define the message + handler under the entity's folder — `application/<entity>/commands/`",
        "   (write) or `application/<entity>/queries/` (read). New entity? Create a new folder with",
        "   `commands/` and `queries/` inside, mirroring `sample_item/`:",
        "",
        "```python",
        "@dataclass(slots=True)",
        "class ArchiveSampleItemCommand(Command):",
        "    item_id: str",
        "",
        "",
        "class ArchiveSampleItemHandler:",
        "    def __init__(self, repository: SampleItemRepository):",
        "        self._repository = repository",
        "",
        "    async def handle(self, command: ArchiveSampleItemCommand) -> None:",
        "        ...",
        "```",
        "",
        "   The handler is discovered and wired **automatically** at startup — no registration code.",
        "   Its constructor dependencies are injected by type; only a brand-new service type would",
        "   need one new entry in the container's `services={...}` map.",
        "",
        "2. (Optional) Add validation rules by defining `ArchiveSampleItemCommandValidator` in the",
        "   SAME file — it is discovered exactly like the handler, no registration needed either:",
        "",
        "```python",
        "class ArchiveSampleItemCommandValidator(Validator):",
        "    def __init__(self):",
        "        super().__init__()",
        '        self.rule_for("item_id", lambda c: c.item_id).not_empty()',
        "```",
        "",
        "3. Expose it: add ONE new file under `api/routes/<entity>/` (e.g. `archive_sample_item.py`) with its own",
        "   `router` and single endpoint that sends the message — routes register themselves automatically too:",
        "",
        "```python",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.post("/{item_id}/archive")',
        "async def archive_sample_item(item_id: str, request: Request):",
        "    await request.app.state.container.mediator.send(ArchiveSampleItemCommand(item_id=item_id))",
        '    return success_response(message="Sample item archived")',
        "```",
        "",
        "### Service ports (interfaces)",
        "",
        "Cross-cutting services follow the .NET pattern — interface in the application layer,",
        "concrete implementation (adapter) in infrastructure, chosen and wired in the container:",
        "",
        "- `application/common/interfaces.py` defines the port, e.g. `IEmailSender`",
        "- `infrastructure/services/console_email_sender.py` implements it (logs instead of real SMTP)",
        "- `infrastructure/bootstrap/container.py` instantiates the concrete class and injects it into handlers",
        "",
        "To go to production email, implement `IEmailSender` with SMTP/SendGrid in",
        "`infrastructure/services/` and swap one line in the container — handlers never change.",
        "Add your own ports (`IPaymentGateway`, `ISmsSender`, ...) the same way.",
        "",
        "### Pipeline behaviors (MediatR-style)",
        "",
        "`corewishlib.cqrs.PipelineBehavior` wraps every `mediator.send()` call — the same role as",
        "MediatR's `IPipelineBehavior<TRequest, TResponse>`. Two are wired in the container, outermost first:",
        "",
        "```python",
        "self.mediator.add_behavior(LoggingBehavior())               # logs every command/query + timing",
        "self.mediator.add_behavior(ValidationBehavior(self.mediator.validators))  # rejects invalid ones",
        "```",
        "",
        "Add your own by subclassing `PipelineBehavior` and calling `mediator.add_behavior(...)` once more",
        "(e.g. a transaction-per-command behavior, or metrics/tracing).",
        "",
        "### Validation (FluentValidation-style)",
        "",
        "`corewishlib.validation.Validator` gives commands/queries the same fluent rule syntax as",
        "FluentValidation's `AbstractValidator<T>`. See `CreateSampleItemCommandValidator` in",
        "`application/sample_item/commands/create_sample_item.py` and `RegisterUserCommandValidator`",
        "in `application/user/commands/register_user.py` for working examples:",
        "",
        "```python",
        "class CreateSampleItemCommandValidator(Validator):",
        "    def __init__(self):",
        "        super().__init__()",
        '        self.rule_for("name", lambda c: c.name).not_empty().max_length(120)',
        "```",
        "",
        "Validators are discovered the same way as handlers — a `XxxCommandValidator`/`XxxQueryValidator`",
        "class in the same file, zero registration code. Note the DTOs already enforce the same limits",
        "at the HTTP boundary (pydantic `Field(...)`); validating the *command* too means it stays valid",
        "even when built from somewhere other than an HTTP request (a background job, another handler, a test).",
        "",
        "### Mapping (AutoMapper-style)",
        "",
        "`corewishlib.mapping.default_mapper` gives entity->DTO conversion the same shape as AutoMapper's",
        "`CreateMap<TSource, TDest>()` + `Map<TDest>(source)`. Declared once per DTO module (see",
        "`application/sample_item/dto.py`), then reused everywhere via the small `to_x_dto()` helper:",
        "",
        "```python",
        "default_mapper.create_map(SampleItem, SampleItemDTO, extra={\"tag_count\": lambda item: len(item.tags)})",
        "",
        "def to_sample_item_dto(entity: SampleItem) -> SampleItemDTO:",
        "    return default_mapper.map(entity, SampleItemDTO)",
        "```",
        "",
        "Fields with matching names are copied automatically; `extra` supplies computed or renamed fields",
        "(AutoMapper's `.ForMember(...)`). Field lookup happens once at `create_map()` time, so `map()`",
        "itself is just attribute copying — cheap even when mapping a whole list of entities.",
        "",
        "### Coming from .NET?",
        "",
        "| .NET Clean Architecture | This template |",
        "| --- | --- |",
        "| Controller action | route function in `api/routes/` |",
        '| `[Authorize(Roles = "admin")]` | `dependencies=[authorized("admin")]` |',
        "| MediatR `IRequest` / `IRequestHandler` | `Command`/`Query` dataclass + handler class |",
        '| `services.AddMediatR(assembly)` scanning | `mediator.register_package("...application", services={...})` |',
        "| Constructor injection by the DI container | handler `__init__` params resolved by type from the service map |",
        "| `await _mediator.Send(command)` | `await container.mediator.send(command)` |",
        "| `IPipelineBehavior<TRequest, TResponse>` | `corewishlib.cqrs.PipelineBehavior` + `mediator.add_behavior(...)` |",
        "| `AbstractValidator<T>` / `RuleFor(...)` | `corewishlib.validation.Validator` + `rule_for(...)` |",
        "| `CreateMap<TSrc, TDest>()` / `Map<TDest>(x)` | `default_mapper.create_map(...)` / `default_mapper.map(x, TDest)` |",
        "| `Application/Common/Interfaces` | `application/common/interfaces.py` |",
        "| `Infrastructure/Services` | `infrastructure/services/` |",
        "| DI registrations in `Program.cs` | `infrastructure/bootstrap/container.py` |",
        "| EF Core entities + repositories | SQLAlchemy models + repository implementations |",
        "",
        "## Included",
        "",
        *included,
        "",
        "## Quick Start",
        "",
        "```bash",
        *quick_start,
        "```",
        "",
        "Interactive API docs are served at <http://127.0.0.1:8000/docs> once running.",
        "",
        "## Endpoints",
        "",
        "| Method | Path | Description |",
        "| --- | --- | --- |",
        "| GET | `/health` | liveness probe (middleware) |",
        "| GET | `/api/v1/system/info` | service metadata + integration health |",
    ]
    if include_auth:
        sections += [
            "| POST | `/api/v1/auth/register` | create a user account |",
            "| POST | `/api/v1/auth/login` | obtain access + refresh tokens |",
            "| POST | `/api/v1/auth/refresh` | rotate tokens using a refresh token |",
            "| POST | `/api/v1/auth/logout` | revoke the refresh session |",
            "| GET | `/api/v1/auth/me` | current authenticated user |",
            "| GET | `/api/v1/sample-items` | list items (authenticated) |",
            "| POST | `/api/v1/sample-items` | create item (roles: admin, editor) |",
            "| PUT | `/api/v1/sample-items/{item_id}` | update item (roles: admin, editor) |",
            "| DELETE | `/api/v1/sample-items/{item_id}` | delete item (role: admin) |",
        ]
    else:
        sections += [
            "| GET | `/api/v1/sample-items` | list items |",
            "| POST | `/api/v1/sample-items` | create item |",
            "| PUT | `/api/v1/sample-items/{item_id}` | update item |",
            "| DELETE | `/api/v1/sample-items/{item_id}` | delete item |",
        ]
    sections += [
        "| WS | `/ws/notifications` | demo websocket |",
        "",
        "## Configuration",
        "",
        "All settings live in `src/__PACKAGE_NAME__/infrastructure/config/settings.py` and are",
        "loaded from environment variables or `.env` (see the documented `.env.example`).",
    ]
    if include_auth:
        sections += [
            "",
            "## Authorization",
            "",
            "Protect endpoints with the `authorized(...)` dependency — similar to .NET's `[Authorize]`:",
            "",
            "```python",
            "from __PACKAGE_NAME__.api.dependencies.authorization import authorized",
            "",
            "",
            '@router.get("/admin", dependencies=[authorized("admin")])',
            "async def admin_only():",
            '    return {"ok": True}',
            "```",
            "",
            "Use `authorized()` without roles when authentication alone is enough, or",
            "`authorize_route(...)` to attach authorization on the route decorator itself.",
        ]
    if include_persistence:
        sections += [
            "",
            "## Database Commands",
            "",
            "```bash",
            "python scripts/manage_db.py upgrade                # apply migrations",
            'python scripts/manage_db.py revision "add_orders"  # autogenerate a migration',
            "python scripts/manage_db.py downgrade              # revert one revision",
            "python scripts/manage_db.py seed                   # run registered seeders",
            "```",
        ]
    if include_ai:
        sections += [
            "",
            "## AI Assistant",
            "",
            "`POST /api/v1/assistant/ask` answers questions with an LLM agent that can call",
            "application tools (function calling) — here: listing and fetching sample items.",
            "",
            "- `application/assistant/tools.py` — the tools the model may call. Add a function,",
            "  decorate it with `@tool`, write a clear docstring: that is the whole integration.",
            "  (.NET analogy: Semantic Kernel plugin functions.)",
            "- `application/assistant/commands/ask_assistant.py` — the use case (CQRS command).",
            "- `infrastructure/integrations/assistant_agent.py` — picks the model provider from settings.",
            "",
            "Enable it in `.env`: `ENABLE_AI=true`, then either set `ANTHROPIC_API_KEY` (default",
            "provider, Claude) or `AI_PROVIDER=openai` with `AI_MODEL`/`AI_BASE_URL` for OpenAI or any",
            "OpenAI-compatible server (vLLM, Ollama, ...). While disabled the endpoint returns 503.",
            "",
            "Tests never call a real model: they script the conversation with",
            "`corewishlib.ai.ScriptedChatModel` (see `tests/test_assistant.py`).",
        ]
    sections += [
        "",
        "## Testing",
        "",
        "```bash",
        "pip install -e .[dev]",
        "pytest",
        "```",
        "",
        "Tests run against an isolated client — integrations are forced off"
        + (" and a throwaway SQLite database is used." if include_persistence else "."),
        "",
        "## Linting",
        "",
        "```bash",
        "ruff check src tests",
        "```",
    ]
    if include_docker:
        sections += [
            "",
            "## Docker",
            "",
            "```bash",
            "docker compose up --build",
            "```",
        ]
    if include_devcontainer:
        sections += [
            "",
            "## Dev Container",
            "",
            "Open the folder in VS Code and choose *Reopen in Container* to develop inside Docker.",
        ]
    return "\n".join(sections) + "\n"


# ---------------------------------------------------------------------------
# API layer
# ---------------------------------------------------------------------------

def _render_app_py(include_tracing: bool) -> str:
    """FastAPI application factory with middleware stack and auto-registration."""
    tracing_import = (
        "from corewishlib.tracing import TracingConfig, TracingMiddleware, setup_tracing\n"
        if include_tracing else ""
    )
    tracing_lifespan = (
        "    if settings.ENABLE_TRACING:\n"
        "        # Initialise OpenTelemetry before the first request is served.\n"
        "        setup_tracing(TracingConfig(\n"
        "            service_name=settings.APP_NAME,\n"
        "            service_version=settings.APP_VERSION,\n"
        "            otlp_endpoint=settings.OTLP_ENDPOINT,\n"
        "        ))\n"
        if include_tracing else ""
    )
    tracing_middleware = (
        "\n    if settings.ENABLE_TRACING:\n"
        "        # Adds a span per request and an X-Trace-Id response header.\n"
        "        app.add_middleware(TracingMiddleware, tracer_name=settings.APP_NAME)\n"
        if include_tracing else ""
    )
    return (
        dedent('''\
            """FastAPI application factory.

            Wires together the middleware stack, automatic route/websocket discovery,
            and the service container lifecycle (startup/shutdown).
            """

            from contextlib import asynccontextmanager

            from fastapi import FastAPI

            from corewishlib.middlewares import MiddlewareStack
            from corewishlib.routing import register_routes, register_websockets
        ''')
        + tracing_import
        + dedent('''\

            from __PACKAGE_NAME__.infrastructure.bootstrap.container import ServiceContainer
            from __PACKAGE_NAME__.infrastructure.config.settings import settings
            from __PACKAGE_NAME__.infrastructure.logging.setup import cleanup_logging, configure_logging


            @asynccontextmanager
            async def lifespan(app: FastAPI):
                """Application lifecycle: configure logging, start/stop the service container."""
        ''')
        + tracing_lifespan
        + dedent('''\
                configure_logging(settings)
                container = ServiceContainer(settings)
                await container.startup()
                # Routes access services through request.app.state.container.
                app.state.container = container
                yield
                await container.shutdown()
                cleanup_logging()


            def create_app() -> FastAPI:
                """Build the FastAPI app with middlewares and auto-registered routes."""
                app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)

                # Standard middleware stack. Request-id is outermost so every response
                # (including errors and /health) carries an X-Request-ID header.
                MiddlewareStack.apply(
                    app,
                    request_id=True,
                    health=True,
                    health_path="/health",
                    service_name=settings.APP_NAME,
                    service_version=settings.APP_VERSION,
                    logging=True,
                    log_excluded_paths=["/health"],
                    exception_handler=True,
                    debug=settings.DEBUG,
                    cors=True,
                    cors_origins=settings.cors_origins,
                    # Credentials must never be combined with a wildcard origin.
                    cors_allow_credentials=settings.cors_origins != ["*"],
                    rate_limit=True,
                    rate_limit_rpm=settings.RATE_LIMIT_RPM,
                    compression=True,
                    compression_min_size=512,
                    # nosniff / frame-deny / no-referrer on every response.
                    security_headers=True,
                )
        ''')
        + tracing_middleware
        + (
            "\n"
            "    # Every module in api/routes exposing a `router` attribute is registered\n"
            "    # automatically; api/websockets modules expose `register(app)` instead.\n"
            "    # strict=True: a route module that fails to import stops startup instead\n"
            "    # of silently dropping its endpoints.\n"
            '    register_routes(app, "__PACKAGE_NAME__.api.routes", prefix=settings.API_PREFIX, strict=True)\n'
            '    register_websockets(app, "__PACKAGE_NAME__.api.websockets", strict=True)\n'
            "    return app\n"
        )
    )


def _render_route_list_sample_items(include_auth: bool) -> str:
    """GET /sample-items route file; guarded when auth is enabled."""
    lines = [
        '"""GET /sample-items - list all sample items."""',
        "",
        "from fastapi import APIRouter, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.sample_item.queries.list_sample_items import ListSampleItemsQuery",
        "",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.get("", dependencies=[authorized()])' if include_auth else '@router.get("")',
        "async def list_sample_items(request: Request):",
        '    """List all sample items (CQRS: read side)."""',
        "    items = await request.app.state.container.mediator.send(ListSampleItemsQuery())",
        "    return success_response(",
        '        message="Sample items retrieved successfully",',
        '        data={"items": [item.model_dump() for item in items]},',
        "    )",
    ]
    return "\n".join(lines) + "\n"


def _render_route_get_sample_item(include_auth: bool) -> str:
    """GET /sample-items/{item_id} route file."""
    lines = [
        '"""GET /sample-items/{item_id} - fetch a single sample item."""',
        "",
        "from fastapi import APIRouter, HTTPException, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.sample_item.queries.get_sample_item import GetSampleItemQuery",
        "",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.get("/{item_id}", dependencies=[authorized()])' if include_auth else '@router.get("/{item_id}")',
        "async def get_sample_item(item_id: str, request: Request):",
        '    """Fetch a single sample item by id (CQRS: read side)."""',
        "    item = await request.app.state.container.mediator.send(GetSampleItemQuery(item_id=item_id))",
        "    if item is None:",
        '        raise HTTPException(status_code=404, detail="Sample item not found")',
        '    return success_response(message="Sample item retrieved successfully", data=item.model_dump())',
    ]
    return "\n".join(lines) + "\n"


def _render_route_create_sample_item(include_auth: bool) -> str:
    """POST /sample-items route file; role-guarded when auth is enabled."""
    role_note = " Requires the admin or editor role." if include_auth else ""
    lines = [
        '"""POST /sample-items - create a sample item."""',
        "",
        "from fastapi import APIRouter, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.sample_item.commands.create_sample_item import CreateSampleItemCommand",
        "from __PACKAGE_NAME__.application.sample_item.dto import CreateSampleItemDTO",
        "",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.post("", dependencies=[authorized("admin", "editor")])' if include_auth else '@router.post("")',
        "async def create_sample_item(payload: CreateSampleItemDTO, request: Request):",
        f'    """Create a sample item (CQRS: write side).{role_note}"""',
        "    command = CreateSampleItemCommand(name=payload.name, description=payload.description, tags=payload.tags)",
        "    item = await request.app.state.container.mediator.send(command)",
        '    return success_response(message="Sample item created successfully", data=item.model_dump())',
    ]
    return "\n".join(lines) + "\n"


def _render_route_update_sample_item(include_auth: bool) -> str:
    """PUT /sample-items/{item_id} route file; role-guarded when auth is enabled."""
    role_note = " Requires the admin or editor role." if include_auth else ""
    lines = [
        '"""PUT /sample-items/{item_id} - update an existing sample item."""',
        "",
        "from fastapi import APIRouter, HTTPException, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.sample_item.commands.update_sample_item import UpdateSampleItemCommand",
        "from __PACKAGE_NAME__.application.sample_item.dto import UpdateSampleItemDTO",
        "",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.put("/{item_id}", dependencies=[authorized("admin", "editor")])' if include_auth else '@router.put("/{item_id}")',
        "async def update_sample_item(item_id: str, payload: UpdateSampleItemDTO, request: Request):",
        f'    """Update an existing sample item (CQRS: write side).{role_note}"""',
        "    command = UpdateSampleItemCommand(item_id=item_id, name=payload.name, description=payload.description, tags=payload.tags)",
        "    item = await request.app.state.container.mediator.send(command)",
        "    if item is None:",
        '        raise HTTPException(status_code=404, detail="Sample item not found")',
        '    return success_response(message="Sample item updated successfully", data=item.model_dump())',
    ]
    return "\n".join(lines) + "\n"


def _render_route_delete_sample_item(include_auth: bool) -> str:
    """DELETE /sample-items/{item_id} route file; admin-only when auth is enabled."""
    role_note = " Requires the admin role." if include_auth else ""
    lines = [
        '"""DELETE /sample-items/{item_id} - delete a sample item."""',
        "",
        "from fastapi import APIRouter, HTTPException, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.sample_item.commands.delete_sample_item import DeleteSampleItemCommand",
        "",
        'router = APIRouter(prefix="/sample-items", tags=["sample-items"])',
        "",
        "",
        '@router.delete("/{item_id}", dependencies=[authorized("admin")])' if include_auth else '@router.delete("/{item_id}")',
        "async def delete_sample_item(item_id: str, request: Request):",
        f'    """Delete a sample item (CQRS: write side).{role_note}"""',
        "    deleted = await request.app.state.container.mediator.send(DeleteSampleItemCommand(item_id=item_id))",
        "    if not deleted:",
        '        raise HTTPException(status_code=404, detail="Sample item not found")',
        '    return success_response(message="Sample item deleted successfully", data={"deleted": True})',
    ]
    return "\n".join(lines) + "\n"


_ROUTE_SYSTEM_INFO = dedent('''\
    """GET /system/info - service metadata and integration health."""

    from fastapi import APIRouter, Request

    from corewishlib.responses import success_response

    router = APIRouter(prefix="/system", tags=["system"])


    @router.get("/info")
    async def get_system_info(request: Request):
        """Report service name/version plus the health of optional integrations."""
        container = request.app.state.container
        return success_response(
            message="System information retrieved successfully",
            data={
                "service": container.settings.APP_NAME,
                "version": container.settings.APP_VERSION,
                "debug": container.settings.DEBUG,
                "integrations": container.integration_summary(),
                "health": container.health_tracker.summary(),
            },
        )
''')


_ROUTE_SYSTEM_ADMIN_ONLY = dedent('''\
    """GET /system/admin-only - role-guard demo using authorize_route."""

    from fastapi import APIRouter

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.api.dependencies.authorization import authorize_route

    router = APIRouter(prefix="/system", tags=["system"])


    @authorize_route(router.get, "/admin-only", roles=("admin",))
    async def admin_only():
        """Example of attaching authorization directly on the route decorator."""
        return success_response(message="Admin access granted", data={"authorized": True})
''')


_AUTH_DEPENDENCY = dedent('''\
    """Authentication dependency: resolves the current user from a Bearer token."""

    from fastapi import Depends, HTTPException, Request, status
    from fastapi.security import OAuth2PasswordBearer

    from __PACKAGE_NAME__.application.user.queries.get_current_user import GetCurrentUserQuery

    # tokenUrl only feeds the OpenAPI docs "Authorize" dialog.
    oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


    async def get_current_user(request: Request, token: str = Depends(oauth2_scheme)):
        """Validate the access token and return the current user DTO (401 otherwise)."""
        user = await request.app.state.container.mediator.send(GetCurrentUserQuery(access_token=token))
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
            )
        return user
''')


_AUTHORIZATION_HELPERS = dedent('''\
    """Role-based authorization helpers built on corewishlib.

    `authorized(...)` returns a dependency for the `dependencies=[...]` list;
    `authorize_route(...)` wraps a route decorator instead. Both accept role
    names — with no roles, authentication alone is required.
    """

    from corewishlib.auth import authorize, authorized_route as _authorized_route

    from __PACKAGE_NAME__.api.dependencies.auth import get_current_user


    def authorized(*roles: str):
        """Dependency guard: `dependencies=[authorized("admin")]`."""
        role_list = [role for role in roles if role]
        return authorize(get_current_user, roles=role_list or None)


    def authorize_route(route_factory, *route_args, roles: tuple[str, ...] = (), **route_kwargs):
        """Decorator-style guard: `@authorize_route(router.get, "/path", roles=("admin",))`."""
        role_list = [role for role in roles if role]
        return _authorized_route(
            route_factory,
            *route_args,
            current_user_dependency=get_current_user,
            roles=role_list or None,
            **route_kwargs,
        )
''')


_ROUTE_USER_REGISTER = dedent('''\
    """POST /auth/register - create a new user account."""

    from fastapi import APIRouter, HTTPException, Request, status

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.application.user.commands.register_user import RegisterUserCommand
    from __PACKAGE_NAME__.application.user.dto import RegisterUserDTO

    router = APIRouter(prefix="/auth", tags=["auth"])


    @router.post("/register")
    async def register_user(payload: RegisterUserDTO, request: Request):
        """Create a new user account (fails with 409 when the email is taken)."""
        command = RegisterUserCommand(email=str(payload.email), password=payload.password, full_name=payload.full_name)
        try:
            user = await request.app.state.container.mediator.send(command)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        return success_response(message="User registered successfully", data=user.model_dump())
''')


_ROUTE_USER_LOGIN = dedent('''\
    """POST /auth/login - verify credentials and issue a token pair."""

    from fastapi import APIRouter, HTTPException, Request, status

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.application.user.commands.login import LoginCommand
    from __PACKAGE_NAME__.application.user.dto import LoginRequestDTO

    router = APIRouter(prefix="/auth", tags=["auth"])


    @router.post("/login")
    async def login(payload: LoginRequestDTO, request: Request):
        """Verify credentials and hand out an access/refresh token pair."""
        command = LoginCommand(email=str(payload.email), password=payload.password)
        result = await request.app.state.container.mediator.send(command)
        if result is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        return success_response(message="Login successful", data=result.model_dump())
''')


_ROUTE_USER_REFRESH = dedent('''\
    """POST /auth/refresh - rotate the token pair using a refresh token."""

    from fastapi import APIRouter, HTTPException, Request, status

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.application.user.commands.refresh_tokens import RefreshTokensCommand
    from __PACKAGE_NAME__.application.user.dto import RefreshTokenDTO

    router = APIRouter(prefix="/auth", tags=["auth"])


    @router.post("/refresh")
    async def refresh(payload: RefreshTokenDTO, request: Request):
        """Rotate tokens: the used refresh session is revoked and a new pair issued."""
        command = RefreshTokensCommand(refresh_token=payload.refresh_token)
        result = await request.app.state.container.mediator.send(command)
        if result is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        return success_response(message="Token refreshed successfully", data=result.model_dump())
''')


_ROUTE_USER_LOGOUT = dedent('''\
    """POST /auth/logout - revoke the refresh session."""

    from fastapi import APIRouter, Request

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.application.user.commands.logout import LogoutCommand
    from __PACKAGE_NAME__.application.user.dto import RefreshTokenDTO

    router = APIRouter(prefix="/auth", tags=["auth"])


    @router.post("/logout")
    async def logout(payload: RefreshTokenDTO, request: Request):
        """Revoke the refresh session so it can no longer mint new tokens."""
        revoked = await request.app.state.container.mediator.send(LogoutCommand(refresh_token=payload.refresh_token))
        return success_response(message="Logout successful", data={"revoked": revoked})
''')


_ROUTE_USER_ME = dedent('''\
    """GET /auth/me - profile of the authenticated user."""

    from fastapi import APIRouter, Depends

    from corewishlib.responses import success_response

    from __PACKAGE_NAME__.api.dependencies.auth import get_current_user

    router = APIRouter(prefix="/auth", tags=["auth"])


    @router.get("/me")
    async def me(current_user=Depends(get_current_user)):
        """Return the profile of the authenticated user."""
        return success_response(message="Current user retrieved successfully", data=current_user.model_dump())
''')


_WEBSOCKET_NOTIFICATIONS = dedent('''\
    """Demo websocket endpoint, discovered by corewishlib's register_websockets()."""

    from fastapi import FastAPI, WebSocket, WebSocketDisconnect


    def register(app: FastAPI):
        """Called automatically at startup by register_websockets()."""

        @app.websocket("/ws/notifications")
        async def notifications_socket(websocket: WebSocket):
            # Simple echo socket — replace with your own notification logic.
            await websocket.accept()
            await websocket.send_json({"message": "Websocket connected", "service": "__SERVICE_NAME__"})
            try:
                while True:
                    text = await websocket.receive_text()
                    await websocket.send_json({"echo": text})
            except WebSocketDisconnect:
                pass
''')


# ---------------------------------------------------------------------------
# Application layer (DTOs + services)
# ---------------------------------------------------------------------------

_SAMPLE_ITEM_DTO = dedent('''\
    """DTOs for the sample-items feature (request/response models)."""

    from datetime import datetime

    from pydantic import BaseModel, Field

    from corewishlib.mapping import default_mapper

    from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem


    class CreateSampleItemDTO(BaseModel):
        """Request body for creating a sample item."""

        name: str = Field(..., min_length=1, max_length=120)
        description: str = Field(default="", max_length=500)
        tags: list[str] = Field(default_factory=list)


    class UpdateSampleItemDTO(BaseModel):
        """Request body for updating an existing sample item."""

        name: str = Field(..., min_length=1, max_length=120)
        description: str = Field(default="", max_length=500)
        tags: list[str] = Field(default_factory=list)


    class SampleItemDTO(BaseModel):
        """Response shape for a sample item."""

        id: str
        name: str
        description: str
        tags: list[str]
        created_at: datetime
        # Computed field - demonstrates AutoMapper-style custom member mapping
        # (.NET: .ForMember(d => d.TagCount, opt => opt.MapFrom(s => s.Tags.Count))).
        tag_count: int


    # AutoMapper-style: declare the mapping once at import time. "id", "name",
    # "description", "tags", and "created_at" are copied automatically because
    # SampleItem declares fields with the same names; "tag_count" is computed.
    default_mapper.create_map(SampleItem, SampleItemDTO, extra={"tag_count": lambda item: len(item.tags)})


    def to_sample_item_dto(entity: SampleItem) -> SampleItemDTO:
        """Map the domain entity to its API-facing DTO (shared by all handlers)."""
        return default_mapper.map(entity, SampleItemDTO)
''')


_AUTH_DTO = dedent('''\
    """DTOs for the auth feature (request/response models)."""

    from datetime import datetime

    from pydantic import BaseModel, EmailStr, Field

    from corewishlib.mapping import default_mapper

    from __PACKAGE_NAME__.domain.entities.user import User


    class RegisterUserDTO(BaseModel):
        """Request body for user registration."""

        email: EmailStr
        password: str = Field(..., min_length=8)
        full_name: str = Field(..., min_length=1, max_length=120)


    class LoginRequestDTO(BaseModel):
        """Request body for login."""

        email: EmailStr
        password: str


    class RefreshTokenDTO(BaseModel):
        """Request body carrying a refresh token (refresh + logout)."""

        refresh_token: str


    class AuthUserDTO(BaseModel):
        """Public view of a user (never exposes the password hash)."""

        id: str
        email: EmailStr
        full_name: str
        roles: list[str]
        is_active: bool
        created_at: datetime
        last_login_at: datetime | None = None


    class AuthTokenResponseDTO(BaseModel):
        """Token pair returned by login and refresh."""

        access_token: str
        refresh_token: str
        token_type: str
        expires_in: int
        refresh_expires_in: int
        user: AuthUserDTO


    # AutoMapper-style: AuthUserDTO's fields are a strict subset of User's (no
    # password_hash on the DTO), so every field is copied automatically -
    # password_hash can never leak because the mapper only ever pulls fields
    # the DESTINATION declares.
    default_mapper.create_map(User, AuthUserDTO)


    def to_auth_user_dto(user: User) -> AuthUserDTO:
        """Map the domain user to its public DTO (shared by all auth handlers)."""
        return default_mapper.map(user, AuthUserDTO)
''')


_CREATE_SAMPLE_ITEM_COMMAND = dedent('''\
    """Create-sample-item use case (write side).

    CQRS: a command carries the intent to change state; its handler owns the
    use-case logic. One command class -> exactly one handler.
    """

    from dataclasses import dataclass, field
    from uuid import uuid4

    from corewishlib.cqrs import Command
    from corewishlib.utils import utc_now_naive
    from corewishlib.validation import Validator

    from __PACKAGE_NAME__.application.sample_item.dto import SampleItemDTO, to_sample_item_dto
    from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    @dataclass(slots=True)
    class CreateSampleItemCommand(Command):
        name: str
        description: str = ""
        tags: list[str] = field(default_factory=list)


    class CreateSampleItemCommandValidator(Validator):
        """FluentValidation-style rules for CreateSampleItemCommand.

        Discovered and wired automatically (naming convention: "<Command>Validator"
        in the same file) - no registration code needed. The DTO already enforces
        these same limits at the HTTP boundary; validating the command too means a
        command built from *any* caller (a background job, another handler, a
        test) is still guaranteed valid before the handler ever runs.
        """

        def __init__(self):
            super().__init__()
            self.rule_for("name", lambda c: c.name).not_empty().max_length(120)
            self.rule_for("description", lambda c: c.description).max_length(500)


    class CreateSampleItemHandler:
        def __init__(self, repository: SampleItemRepository):
            self._repository = repository

        async def handle(self, command: CreateSampleItemCommand) -> SampleItemDTO:
            """Create and persist a new sample item."""
            entity = SampleItem(
                id=str(uuid4()),
                name=command.name,
                description=command.description,
                tags=command.tags,
                created_at=utc_now_naive(),
            )
            return to_sample_item_dto(await self._repository.add(entity))
''')


_UPDATE_SAMPLE_ITEM_COMMAND = dedent('''\
    """Update-sample-item use case (write side)."""

    from dataclasses import dataclass, field

    from corewishlib.cqrs import Command

    from __PACKAGE_NAME__.application.sample_item.dto import SampleItemDTO, to_sample_item_dto
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    @dataclass(slots=True)
    class UpdateSampleItemCommand(Command):
        item_id: str
        name: str
        description: str = ""
        tags: list[str] = field(default_factory=list)


    class UpdateSampleItemHandler:
        def __init__(self, repository: SampleItemRepository):
            self._repository = repository

        async def handle(self, command: UpdateSampleItemCommand) -> SampleItemDTO | None:
            """Update an existing item; returns None when it does not exist."""
            entity = await self._repository.get_by_id(command.item_id)
            if entity is None:
                return None
            entity.name = command.name
            entity.description = command.description
            entity.tags = command.tags
            return to_sample_item_dto(await self._repository.update(entity))
''')


_DELETE_SAMPLE_ITEM_COMMAND = dedent('''\
    """Delete-sample-item use case (write side)."""

    from dataclasses import dataclass

    from corewishlib.cqrs import Command

    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    @dataclass(slots=True)
    class DeleteSampleItemCommand(Command):
        item_id: str


    class DeleteSampleItemHandler:
        def __init__(self, repository: SampleItemRepository):
            self._repository = repository

        async def handle(self, command: DeleteSampleItemCommand) -> bool:
            """Delete the item. Returns False when it did not exist."""
            return await self._repository.delete(command.item_id)
''')


_GET_SAMPLE_ITEM_QUERY = dedent('''\
    """Get-sample-item use case (read side).

    CQRS: a query is read-only — its handler never mutates state.
    """

    from dataclasses import dataclass

    from corewishlib.cqrs import Query

    from __PACKAGE_NAME__.application.sample_item.dto import SampleItemDTO, to_sample_item_dto
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    @dataclass(slots=True)
    class GetSampleItemQuery(Query):
        item_id: str


    class GetSampleItemHandler:
        def __init__(self, repository: SampleItemRepository):
            self._repository = repository

        async def handle(self, query: GetSampleItemQuery) -> SampleItemDTO | None:
            """Return one item, or None when it does not exist."""
            entity = await self._repository.get_by_id(query.item_id)
            return to_sample_item_dto(entity) if entity else None
''')


_LIST_SAMPLE_ITEMS_QUERY = dedent('''\
    """List-sample-items use case (read side)."""

    from dataclasses import dataclass

    from corewishlib.cqrs import Query

    from __PACKAGE_NAME__.application.sample_item.dto import SampleItemDTO, to_sample_item_dto
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    @dataclass(slots=True)
    class ListSampleItemsQuery(Query):
        """No parameters — returns every item, newest first."""


    class ListSampleItemsHandler:
        def __init__(self, repository: SampleItemRepository):
            self._repository = repository

        async def handle(self, query: ListSampleItemsQuery) -> list[SampleItemDTO]:
            return [to_sample_item_dto(entity) for entity in await self._repository.list_all()]
''')


_TOKEN_ISSUER = dedent('''\
    """Shared token issuance used by the login and refresh command handlers.

    Lives directly in the user feature slice because both handlers belong to
    it — the handlers themselves stay thin and single-purpose.

    Token strategy:
    - Access tokens are stateless JWTs, validated by signature and expiry only.
    - Refresh tokens are additionally tracked as revocable sessions (hashed);
      refresh rotates the session, logout revokes it.
    """

    import hashlib
    from datetime import datetime, timezone

    from corewishlib.auth import JWTManager
    from corewishlib.utils import utc_now_naive

    from __PACKAGE_NAME__.application.user.dto import AuthTokenResponseDTO, to_auth_user_dto
    from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
    from __PACKAGE_NAME__.domain.entities.user import User
    from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository


    def hash_token(token: str) -> str:
        """Only a hash of the refresh token is ever stored, never the token itself."""
        return hashlib.sha256(token.encode("utf-8")).hexdigest()


    class TokenIssuer:
        def __init__(self, jwt_manager: JWTManager, refresh_token_session_repository: RefreshTokenSessionRepository):
            self._jwt_manager = jwt_manager
            self._refresh_sessions = refresh_token_session_repository

        async def issue_for(self, user: User) -> AuthTokenResponseDTO:
            """Create an access/refresh pair and persist the matching refresh session."""
            token_pair = self._jwt_manager.create_token_pair(subject=user.id, username=user.email, roles=user.roles)
            refresh_payload = self._jwt_manager.verify_token(token_pair.refresh_token, expected_type="refresh")
            await self._refresh_sessions.add(
                RefreshTokenSession(
                    id=refresh_payload["jti"],
                    user_id=user.id,
                    token_hash=hash_token(token_pair.refresh_token),
                    # Stored naive-UTC to match the database column convention.
                    expires_at=datetime.fromtimestamp(refresh_payload["exp"], tz=timezone.utc).replace(tzinfo=None),
                    created_at=utc_now_naive(),
                    revoked_at=None,
                )
            )
            return AuthTokenResponseDTO(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type=token_pair.token_type,
                expires_in=token_pair.expires_in,
                refresh_expires_in=token_pair.refresh_expires_in,
                user=to_auth_user_dto(user),
            )
''')


_REGISTER_USER_COMMAND = dedent('''\
    """Register-user use case (write side).

    Also demonstrates using an application port (IEmailSender): the handler
    depends on the interface, the container injects the concrete adapter.
    """

    from dataclasses import dataclass
    from uuid import uuid4

    from corewishlib.auth import PasswordHasher
    from corewishlib.cqrs import Command
    from corewishlib.validation import Validator

    from __PACKAGE_NAME__.application.common.interfaces import IEmailSender
    from __PACKAGE_NAME__.application.user.dto import AuthUserDTO, to_auth_user_dto
    from __PACKAGE_NAME__.domain.entities.user import User
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


    @dataclass(slots=True)
    class RegisterUserCommand(Command):
        email: str
        password: str
        full_name: str


    class RegisterUserCommandValidator(Validator):
        """FluentValidation-style rules for RegisterUserCommand.

        Discovered and wired automatically alongside the handler. Keeps
        registration self-validating even if a command were ever built
        outside the HTTP layer (e.g. from an admin script or a test).
        """

        def __init__(self):
            super().__init__()
            self.rule_for("email", lambda c: c.email).not_empty().email()
            self.rule_for("password", lambda c: c.password).min_length(8)
            self.rule_for("full_name", lambda c: c.full_name).not_empty().max_length(120)


    class RegisterUserHandler:
        def __init__(self, user_repository: UserRepository, password_hasher: PasswordHasher, email_sender: IEmailSender):
            self._users = user_repository
            self._password_hasher = password_hasher
            self._email_sender = email_sender

        async def handle(self, command: RegisterUserCommand) -> AuthUserDTO:
            """Create a user with the default 'user' role. Raises ValueError on duplicate email."""
            existing = await self._users.get_by_email(command.email)
            if existing is not None:
                raise ValueError("A user with this email already exists")
            user = User(
                id=str(uuid4()),
                email=command.email.lower(),
                full_name=command.full_name,
                password_hash=self._password_hasher.hash_password(command.password),
                roles=["user"],
                is_active=True,
            )
            created = await self._users.add(user)
            # Port in action: which sender runs is decided in the container.
            await self._email_sender.send(
                to=created.email,
                subject="Welcome to __SERVICE_NAME__",
                body=f"Hi {created.full_name}, your account is ready.",
            )
            return to_auth_user_dto(created)
''')


_LOGIN_COMMAND = dedent('''\
    """Login use case (write side — updates last_login_at and creates a refresh session)."""

    from dataclasses import dataclass

    from corewishlib.auth import PasswordHasher
    from corewishlib.cqrs import Command
    from corewishlib.utils import utc_now_naive

    from __PACKAGE_NAME__.application.user.dto import AuthTokenResponseDTO
    from __PACKAGE_NAME__.application.user.token_issuer import TokenIssuer
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


    @dataclass(slots=True)
    class LoginCommand(Command):
        email: str
        password: str


    class LoginHandler:
        def __init__(self, user_repository: UserRepository, password_hasher: PasswordHasher, token_issuer: TokenIssuer):
            self._users = user_repository
            self._password_hasher = password_hasher
            self._token_issuer = token_issuer

        async def handle(self, command: LoginCommand) -> AuthTokenResponseDTO | None:
            """Verify credentials; returns None on any failure (no detail leaks)."""
            user = await self._users.get_by_email(command.email)
            if user is None or not user.is_active:
                return None
            if not self._password_hasher.verify_password(command.password, user.password_hash):
                return None
            user.last_login_at = utc_now_naive()
            user = await self._users.update(user)
            return await self._token_issuer.issue_for(user)
''')


_REFRESH_TOKENS_COMMAND = dedent('''\
    """Refresh-tokens use case (write side — rotates the refresh session)."""

    from dataclasses import dataclass

    from corewishlib.auth import JWTManager
    from corewishlib.cqrs import Command

    from __PACKAGE_NAME__.application.user.dto import AuthTokenResponseDTO
    from __PACKAGE_NAME__.application.user.token_issuer import TokenIssuer, hash_token
    from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


    @dataclass(slots=True)
    class RefreshTokensCommand(Command):
        refresh_token: str


    class RefreshTokensHandler:
        def __init__(
            self,
            user_repository: UserRepository,
            refresh_token_session_repository: RefreshTokenSessionRepository,
            jwt_manager: JWTManager,
            token_issuer: TokenIssuer,
        ):
            self._users = user_repository
            self._refresh_sessions = refresh_token_session_repository
            self._jwt_manager = jwt_manager
            self._token_issuer = token_issuer

        async def handle(self, command: RefreshTokensCommand) -> AuthTokenResponseDTO | None:
            """Rotate the token pair: validate + revoke the old session, issue a new one."""
            try:
                payload = self._jwt_manager.verify_token(command.refresh_token, expected_type="refresh")
            except Exception:
                return None
            session = await self._refresh_sessions.get_active(payload["jti"])
            if session is None or session.token_hash != hash_token(command.refresh_token):
                return None
            user = await self._users.get_by_id(payload["sub"])
            if user is None or not user.is_active:
                return None
            await self._refresh_sessions.revoke(payload["jti"])
            return await self._token_issuer.issue_for(user)
''')


_LOGOUT_COMMAND = dedent('''\
    """Logout use case (write side — revokes the refresh session)."""

    from dataclasses import dataclass

    from corewishlib.auth import JWTManager
    from corewishlib.cqrs import Command

    from __PACKAGE_NAME__.application.user.token_issuer import hash_token
    from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository


    @dataclass(slots=True)
    class LogoutCommand(Command):
        refresh_token: str


    class LogoutHandler:
        def __init__(self, refresh_token_session_repository: RefreshTokenSessionRepository, jwt_manager: JWTManager):
            self._refresh_sessions = refresh_token_session_repository
            self._jwt_manager = jwt_manager

        async def handle(self, command: LogoutCommand) -> bool:
            """Revoke the refresh session. Returns False when it was already inactive."""
            try:
                payload = self._jwt_manager.verify_token(command.refresh_token, expected_type="refresh")
            except Exception:
                return False
            session = await self._refresh_sessions.get_active(payload["jti"])
            if session is None or session.token_hash != hash_token(command.refresh_token):
                return False
            return await self._refresh_sessions.revoke(payload["jti"])
''')


_GET_CURRENT_USER_QUERY = dedent('''\
    """Current-user lookup (read side) — used by the authentication dependency."""

    from dataclasses import dataclass

    from corewishlib.auth import JWTManager
    from corewishlib.cqrs import Query

    from __PACKAGE_NAME__.application.user.dto import AuthUserDTO, to_auth_user_dto
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


    @dataclass(slots=True)
    class GetCurrentUserQuery(Query):
        access_token: str


    class GetCurrentUserHandler:
        def __init__(self, user_repository: UserRepository, jwt_manager: JWTManager):
            self._users = user_repository
            self._jwt_manager = jwt_manager

        async def handle(self, query: GetCurrentUserQuery) -> AuthUserDTO | None:
            """Resolve the user behind an access token; None when invalid/expired."""
            try:
                payload = self._jwt_manager.verify_token(query.access_token, expected_type="access")
            except Exception:
                return None
            user = await self._users.get_by_id(payload["sub"])
            if user is None or not user.is_active:
                return None
            return to_auth_user_dto(user)
''')


# ---------------------------------------------------------------------------
# Application service ports (.NET-style: interface here, concrete in infrastructure)
# ---------------------------------------------------------------------------

_APPLICATION_INTERFACES = dedent('''\
    """Application-layer service contracts (ports).

    Same idea as .NET Clean Architecture's Application/Common/Interfaces:
    the interface lives here, the concrete implementation lives in
    infrastructure/services, and the container decides which implementation
    to inject. Handlers depend only on these abstractions — swapping SMTP for
    SendGrid (or a fake in tests) never touches application code.

    Add your own ports here (IPaymentGateway, ISmsSender, IClock, ...).
    """

    from abc import ABC, abstractmethod


    class IEmailSender(ABC):
        """Outbound email port."""

        @abstractmethod
        async def send(self, to: str, subject: str, body: str) -> None:
            """Deliver an email to a single recipient."""
''')


_CONSOLE_EMAIL_SENDER = dedent('''\
    """Development email sender: writes emails to the log instead of SMTP.

    Concrete adapter for the IEmailSender port. Replace it with a real
    implementation (SMTP, SendGrid, ...) and swap the class in
    infrastructure/bootstrap/container.py — no handler changes required.
    """

    from loguru import logger

    from __PACKAGE_NAME__.application.common.interfaces import IEmailSender


    class ConsoleEmailSender(IEmailSender):
        async def send(self, to: str, subject: str, body: str) -> None:
            logger.info(f"[email -> {to}] {subject} | {body}")
''')


# ---------------------------------------------------------------------------
# Domain layer (entities + repository contracts)
# ---------------------------------------------------------------------------

_SAMPLE_ITEM_ENTITY = dedent('''\
    """SampleItem domain entity — plain data, no framework dependencies."""

    from dataclasses import dataclass, field
    from datetime import datetime

    from corewishlib.utils import utc_now_naive


    @dataclass(slots=True)
    class SampleItem:
        id: str
        name: str
        description: str
        tags: list[str] = field(default_factory=list)
        # Timestamps are naive UTC so they round-trip cleanly through the database.
        created_at: datetime = field(default_factory=utc_now_naive)
''')


_USER_ENTITY = dedent('''\
    """User domain entity — plain data, no framework dependencies."""

    from dataclasses import dataclass, field
    from datetime import datetime

    from corewishlib.utils import utc_now_naive


    @dataclass(slots=True)
    class User:
        id: str
        email: str
        full_name: str
        password_hash: str
        roles: list[str] = field(default_factory=lambda: ["user"])
        is_active: bool = True
        # Timestamps are naive UTC so they round-trip cleanly through the database.
        created_at: datetime = field(default_factory=utc_now_naive)
        last_login_at: datetime | None = None
''')


_REFRESH_SESSION_ENTITY = dedent('''\
    """RefreshTokenSession domain entity.

    One row per issued refresh token; `id` equals the token's JWT `jti` claim
    and only a hash of the token itself is kept.
    """

    from dataclasses import dataclass
    from datetime import datetime


    @dataclass(slots=True)
    class RefreshTokenSession:
        id: str
        user_id: str
        token_hash: str
        expires_at: datetime
        created_at: datetime
        revoked_at: datetime | None = None
''')


_SAMPLE_ITEM_REPOSITORY_CONTRACT = dedent('''\
    """Repository contract for sample items (domain layer).

    Implementations live in infrastructure; the application layer depends
    only on this abstraction.
    """

    from abc import ABC, abstractmethod

    from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem


    class SampleItemRepository(ABC):
        @abstractmethod
        async def add(self, item: SampleItem) -> SampleItem:
            """Persist a new item and return it."""

        @abstractmethod
        async def get_by_id(self, item_id: str) -> SampleItem | None:
            """Return the item, or None when it does not exist."""

        @abstractmethod
        async def list_all(self) -> list[SampleItem]:
            """Return all items, newest first."""

        @abstractmethod
        async def update(self, item: SampleItem) -> SampleItem:
            """Persist changes to an existing item."""

        @abstractmethod
        async def delete(self, item_id: str) -> bool:
            """Remove the item. Returns False when it did not exist."""
''')


_USER_REPOSITORY_CONTRACT = dedent('''\
    """Repository contract for users (domain layer)."""

    from abc import ABC, abstractmethod

    from __PACKAGE_NAME__.domain.entities.user import User


    class UserRepository(ABC):
        @abstractmethod
        async def add(self, user: User) -> User:
            """Persist a new user and return it."""

        @abstractmethod
        async def update(self, user: User) -> User:
            """Persist changes to an existing user."""

        @abstractmethod
        async def get_by_id(self, user_id: str) -> User | None:
            """Return the user, or None when it does not exist."""

        @abstractmethod
        async def get_by_email(self, email: str) -> User | None:
            """Return the user matching the (case-insensitive) email."""
''')


_REFRESH_SESSION_REPOSITORY_CONTRACT = dedent('''\
    """Repository contract for refresh token sessions (domain layer)."""

    from abc import ABC, abstractmethod

    from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession


    class RefreshTokenSessionRepository(ABC):
        @abstractmethod
        async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
            """Persist a new refresh session."""

        @abstractmethod
        async def get_active(self, token_id: str) -> RefreshTokenSession | None:
            """Return the session when it exists, is not revoked, and has not expired."""

        @abstractmethod
        async def revoke(self, token_id: str) -> bool:
            """Mark the session revoked. Returns False when it was already inactive."""
''')


# ---------------------------------------------------------------------------
# Infrastructure layer — database
# ---------------------------------------------------------------------------

_DATABASE_BASE = dedent('''\
    """SQLAlchemy declarative base (2.0 style)."""

    from sqlalchemy.orm import DeclarativeBase


    class Base(DeclarativeBase):
        """Base class shared by every ORM model in this service."""
''')


_DATABASE_SESSION = dedent('''\
    """Database engine and session factory."""

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from __PACKAGE_NAME__.infrastructure.config.settings import settings

    engine_kwargs = {}
    if settings.DATABASE_URL.startswith("sqlite"):
        # SQLite connections are single-thread by default; FastAPI serves sync
        # work from a thread pool, so cross-thread usage must be allowed.
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

    # expire_on_commit=False keeps returned objects usable after commit.
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
''')


_SAMPLE_ITEM_MODEL = dedent('''\
    """ORM mapping for the sample_items table (SQLAlchemy 2.0 typed style)."""

    from datetime import datetime

    from sqlalchemy import JSON, String
    from sqlalchemy.orm import Mapped, mapped_column

    from __PACKAGE_NAME__.infrastructure.database.base import Base


    class SampleItemModel(Base):
        __tablename__ = "sample_items"

        id: Mapped[str] = mapped_column(String(36), primary_key=True)
        name: Mapped[str] = mapped_column(String(120))
        description: Mapped[str] = mapped_column(String(500), default="")
        tags: Mapped[list] = mapped_column(JSON, default=list)
        created_at: Mapped[datetime]
''')


_USER_MODEL = dedent('''\
    """ORM mapping for the users table (SQLAlchemy 2.0 typed style)."""

    from datetime import datetime

    from sqlalchemy import JSON, String
    from sqlalchemy.orm import Mapped, mapped_column

    from __PACKAGE_NAME__.infrastructure.database.base import Base


    class UserModel(Base):
        __tablename__ = "users"

        id: Mapped[str] = mapped_column(String(36), primary_key=True)
        email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
        full_name: Mapped[str] = mapped_column(String(120))
        password_hash: Mapped[str] = mapped_column(String(512))
        roles: Mapped[list] = mapped_column(JSON, default=list)
        is_active: Mapped[bool] = mapped_column(default=True)
        created_at: Mapped[datetime]
        last_login_at: Mapped[datetime | None]
''')


_REFRESH_SESSION_MODEL = dedent('''\
    """ORM mapping for the refresh_token_sessions table (SQLAlchemy 2.0 typed style)."""

    from datetime import datetime

    from sqlalchemy import String
    from sqlalchemy.orm import Mapped, mapped_column

    from __PACKAGE_NAME__.infrastructure.database.base import Base


    class RefreshTokenSessionModel(Base):
        __tablename__ = "refresh_token_sessions"

        # The id is the refresh token's JWT `jti` claim.
        id: Mapped[str] = mapped_column(String(64), primary_key=True)
        user_id: Mapped[str] = mapped_column(String(36), index=True)
        token_hash: Mapped[str] = mapped_column(String(128))
        expires_at: Mapped[datetime]
        created_at: Mapped[datetime]
        revoked_at: Mapped[datetime | None]
''')


def _render_models_init(include_auth: bool) -> str:
    """models/__init__ re-exports every model so Alembic and tests see all tables."""
    if include_auth:
        return dedent('''\
            """ORM models. Importing this package registers every table on Base.metadata."""

            from __PACKAGE_NAME__.infrastructure.database.models.refresh_token_session_model import RefreshTokenSessionModel
            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel

            __all__ = ["RefreshTokenSessionModel", "SampleItemModel", "UserModel"]
        ''')
    return dedent('''\
        """ORM models. Importing this package registers every table on Base.metadata."""

        from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel

        __all__ = ["SampleItemModel"]
    ''')


# ---------------------------------------------------------------------------
# Infrastructure layer — repositories (SQLAlchemy + in-memory)
# ---------------------------------------------------------------------------

_SQLALCHEMY_SAMPLE_ITEM_REPOSITORY = dedent('''\
    """SQLAlchemy implementation of the SampleItemRepository contract."""

    from sqlalchemy import select

    from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository
    from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel


    class SQLAlchemySampleItemRepository(SampleItemRepository):
        def __init__(self, session_factory):
            self._session_factory = session_factory

        async def add(self, item: SampleItem) -> SampleItem:
            with self._session_factory() as session:
                session.add(SampleItemModel(
                    id=item.id,
                    name=item.name,
                    description=item.description,
                    tags=item.tags,
                    created_at=item.created_at,
                ))
                session.commit()
            return item

        async def get_by_id(self, item_id: str) -> SampleItem | None:
            with self._session_factory() as session:
                model = session.get(SampleItemModel, item_id)
                return self._to_domain(model) if model else None

        async def list_all(self) -> list[SampleItem]:
            with self._session_factory() as session:
                models = session.scalars(
                    select(SampleItemModel).order_by(SampleItemModel.created_at.desc())
                ).all()
                return [self._to_domain(model) for model in models]

        async def update(self, item: SampleItem) -> SampleItem:
            with self._session_factory() as session:
                model = session.get(SampleItemModel, item.id)
                if model is None:
                    raise ValueError(f"Sample item {item.id} does not exist")
                model.name = item.name
                model.description = item.description
                model.tags = item.tags
                session.commit()
            return item

        async def delete(self, item_id: str) -> bool:
            with self._session_factory() as session:
                model = session.get(SampleItemModel, item_id)
                if model is None:
                    return False
                session.delete(model)
                session.commit()
                return True

        @staticmethod
        def _to_domain(model: SampleItemModel) -> SampleItem:
            """Map the ORM row back to the pure domain entity."""
            return SampleItem(
                id=model.id,
                name=model.name,
                description=model.description,
                tags=list(model.tags or []),
                created_at=model.created_at,
            )
''')


_SQLALCHEMY_USER_REPOSITORY = dedent('''\
    """SQLAlchemy implementation of the UserRepository contract."""

    from sqlalchemy import select

    from __PACKAGE_NAME__.domain.entities.user import User
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository
    from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel


    class SQLAlchemyUserRepository(UserRepository):
        def __init__(self, session_factory):
            self._session_factory = session_factory

        async def add(self, user: User) -> User:
            with self._session_factory() as session:
                session.add(UserModel(
                    id=user.id,
                    email=user.email,
                    full_name=user.full_name,
                    password_hash=user.password_hash,
                    roles=user.roles,
                    is_active=user.is_active,
                    created_at=user.created_at,
                    last_login_at=user.last_login_at,
                ))
                session.commit()
            return user

        async def update(self, user: User) -> User:
            with self._session_factory() as session:
                model = session.get(UserModel, user.id)
                if model is None:
                    raise ValueError(f"User {user.id} does not exist")
                model.email = user.email
                model.full_name = user.full_name
                model.password_hash = user.password_hash
                model.roles = user.roles
                model.is_active = user.is_active
                model.last_login_at = user.last_login_at
                session.commit()
            return user

        async def get_by_id(self, user_id: str) -> User | None:
            with self._session_factory() as session:
                model = session.get(UserModel, user_id)
                return self._to_domain(model) if model else None

        async def get_by_email(self, email: str) -> User | None:
            with self._session_factory() as session:
                model = session.scalar(select(UserModel).where(UserModel.email == str(email).lower()))
                return self._to_domain(model) if model else None

        @staticmethod
        def _to_domain(model: UserModel) -> User:
            """Map the ORM row back to the pure domain entity."""
            return User(
                id=model.id,
                email=model.email,
                full_name=model.full_name,
                password_hash=model.password_hash,
                roles=list(model.roles or []),
                is_active=model.is_active,
                created_at=model.created_at,
                last_login_at=model.last_login_at,
            )
''')


_SQLALCHEMY_REFRESH_SESSION_REPOSITORY = dedent('''\
    """SQLAlchemy implementation of the RefreshTokenSessionRepository contract.

    Optionally caches active sessions in Redis (write-through with TTL) so the
    hot refresh path avoids a database roundtrip. Works fine without Redis.
    """

    import json

    from corewishlib.utils import utc_now_naive

    from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
    from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository
    from __PACKAGE_NAME__.infrastructure.database.models.refresh_token_session_model import RefreshTokenSessionModel


    class SQLAlchemyRefreshTokenSessionRepository(RefreshTokenSessionRepository):
        def __init__(self, session_factory, redis_client=None, redis_prefix: str = "refresh_session:"):
            self._session_factory = session_factory
            self._redis_client = redis_client
            self._redis_prefix = redis_prefix

        def set_redis_client(self, redis_client) -> None:
            """Attach the Redis cache after startup (the client is created asynchronously)."""
            self._redis_client = redis_client

        async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
            with self._session_factory() as db:
                db.add(RefreshTokenSessionModel(
                    id=session.id,
                    user_id=session.user_id,
                    token_hash=session.token_hash,
                    expires_at=session.expires_at,
                    created_at=session.created_at,
                    revoked_at=session.revoked_at,
                ))
                db.commit()
            await self._cache(session)
            return session

        async def get_active(self, token_id: str) -> RefreshTokenSession | None:
            cached = await self._get_cached(token_id)
            if cached is not None:
                return cached
            with self._session_factory() as db:
                model = db.get(RefreshTokenSessionModel, token_id)
                if model is None or model.revoked_at is not None or model.expires_at <= utc_now_naive():
                    return None
                session = self._to_domain(model)
            await self._cache(session)
            return session

        async def revoke(self, token_id: str) -> bool:
            revoked = False
            with self._session_factory() as db:
                model = db.get(RefreshTokenSessionModel, token_id)
                if model is not None and model.revoked_at is None:
                    model.revoked_at = utc_now_naive()
                    db.commit()
                    revoked = True
            await self._delete_cached(token_id)
            return revoked

        # --- Redis cache helpers (no-ops when Redis is not attached) ---

        async def _cache(self, session: RefreshTokenSession) -> None:
            if self._redis_client is None:
                return
            ttl = int((session.expires_at - utc_now_naive()).total_seconds())
            if ttl <= 0:
                return
            payload = json.dumps({
                "id": session.id,
                "user_id": session.user_id,
                "token_hash": session.token_hash,
                "expires_at": session.expires_at.isoformat(),
                "created_at": session.created_at.isoformat(),
            })
            await self._redis_client.setex(f"{self._redis_prefix}{session.id}", ttl, payload)

        async def _get_cached(self, token_id: str) -> RefreshTokenSession | None:
            if self._redis_client is None:
                return None
            raw = await self._redis_client.get(f"{self._redis_prefix}{token_id}")
            if not raw:
                return None
            from datetime import datetime

            data = json.loads(raw)
            return RefreshTokenSession(
                id=data["id"],
                user_id=data["user_id"],
                token_hash=data["token_hash"],
                expires_at=datetime.fromisoformat(data["expires_at"]),
                created_at=datetime.fromisoformat(data["created_at"]),
                revoked_at=None,
            )

        async def _delete_cached(self, token_id: str) -> None:
            if self._redis_client is None:
                return
            await self._redis_client.delete(f"{self._redis_prefix}{token_id}")

        @staticmethod
        def _to_domain(model: RefreshTokenSessionModel) -> RefreshTokenSession:
            return RefreshTokenSession(
                id=model.id,
                user_id=model.user_id,
                token_hash=model.token_hash,
                expires_at=model.expires_at,
                created_at=model.created_at,
                revoked_at=model.revoked_at,
            )
''')


_IN_MEMORY_SAMPLE_ITEM_REPOSITORY = dedent('''\
    """In-memory implementation of SampleItemRepository (no database required).

    Data is lost on restart — intended for development and lightweight services.
    """

    from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    class InMemorySampleItemRepository(SampleItemRepository):
        def __init__(self):
            self._items: dict[str, SampleItem] = {}

        async def add(self, item: SampleItem) -> SampleItem:
            self._items[item.id] = item
            return item

        async def get_by_id(self, item_id: str) -> SampleItem | None:
            return self._items.get(item_id)

        async def list_all(self) -> list[SampleItem]:
            return sorted(self._items.values(), key=lambda item: item.created_at, reverse=True)

        async def update(self, item: SampleItem) -> SampleItem:
            self._items[item.id] = item
            return item

        async def delete(self, item_id: str) -> bool:
            return self._items.pop(item_id, None) is not None
''')


_IN_MEMORY_USER_REPOSITORY = dedent('''\
    """In-memory implementation of UserRepository (no database required)."""

    from __PACKAGE_NAME__.domain.entities.user import User
    from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


    class InMemoryUserRepository(UserRepository):
        def __init__(self):
            self._users: dict[str, User] = {}
            # Secondary index: lowercase email -> user id.
            self._users_by_email: dict[str, str] = {}

        async def add(self, user: User) -> User:
            self._users[user.id] = user
            self._users_by_email[user.email.lower()] = user.id
            return user

        async def update(self, user: User) -> User:
            self._users[user.id] = user
            self._users_by_email[user.email.lower()] = user.id
            return user

        async def get_by_id(self, user_id: str) -> User | None:
            return self._users.get(user_id)

        async def get_by_email(self, email: str) -> User | None:
            user_id = self._users_by_email.get(str(email).lower())
            return self._users.get(user_id) if user_id else None
''')


_IN_MEMORY_REFRESH_SESSION_REPOSITORY = dedent('''\
    """In-memory implementation of RefreshTokenSessionRepository (no database required)."""

    from corewishlib.utils import utc_now_naive

    from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
    from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository


    class InMemoryRefreshTokenSessionRepository(RefreshTokenSessionRepository):
        def __init__(self):
            self._sessions: dict[str, RefreshTokenSession] = {}

        async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
            self._sessions[session.id] = session
            return session

        async def get_active(self, token_id: str) -> RefreshTokenSession | None:
            session = self._sessions.get(token_id)
            if session is None or session.revoked_at is not None or session.expires_at <= utc_now_naive():
                return None
            return session

        async def revoke(self, token_id: str) -> bool:
            session = self._sessions.get(token_id)
            if session is None or session.revoked_at is not None:
                return False
            session.revoked_at = utc_now_naive()
            return True
''')


# ---------------------------------------------------------------------------
# Infrastructure layer — service container
# ---------------------------------------------------------------------------

def _render_container(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_ai: bool = False,
) -> str:
    """Service container: one renderer for every persistence/auth combination."""
    imports = [
        "from corewishlib.cqrs import LoggingBehavior, Mediator",
        "from corewishlib.events import EventBus",
        "from corewishlib.process import HealthTracker",
        "from corewishlib.validation import ValidationBehavior",
    ]
    if include_auth:
        imports.insert(0, "from corewishlib.auth import JWTManager, PasswordHasher")
    if include_ai:
        imports.insert(0, "from corewishlib.ai import Agent")

    # Only service TYPES are imported — handler classes are discovered by
    # Mediator.register_package(), so new use cases never touch this file.
    app_imports = [
        "from __PACKAGE_NAME__.application.common.interfaces import IEmailSender",
        "from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository",
        "from __PACKAGE_NAME__.infrastructure.services.console_email_sender import ConsoleEmailSender",
    ]
    if include_auth:
        app_imports += [
            "from __PACKAGE_NAME__.application.user.token_issuer import TokenIssuer",
            "from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository",
            "from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository",
        ]
    if include_persistence:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal")

    if include_redis:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.redis_client import create_redis_client")
    if include_rabbitmq:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.rabbitmq_client import create_rabbitmq_publisher")
    if include_minio:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.minio_client import create_minio_service")
    if include_vectordb:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.vectordb_client import create_vector_db_service")
    if include_consul:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.consul_client import create_consul_service")
    if include_ai:
        app_imports.append("from __PACKAGE_NAME__.infrastructure.integrations.assistant_agent import create_assistant_agent")

    if include_persistence:
        app_imports.append(
            "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_sample_item_repository import SQLAlchemySampleItemRepository"
        )
        if include_auth:
            app_imports += [
                "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_refresh_token_session_repository import SQLAlchemyRefreshTokenSessionRepository",
                "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository",
            ]
    else:
        app_imports.append(
            "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_sample_item_repository import InMemorySampleItemRepository"
        )
        if include_auth:
            app_imports += [
                "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_refresh_token_session_repository import InMemoryRefreshTokenSessionRepository",
                "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_user_repository import InMemoryUserRepository",
            ]
    app_imports.sort()

    init_lines = [
        "        self.settings = settings",
        "        # Tracks per-component health, surfaced at /api/v1/system/info.",
        "        self.health_tracker = HealthTracker()",
        "        # In-process domain event bus: subscribe handlers with @self.event_bus.subscribe(EventType).",
        "        self.event_bus = EventBus()",
        "",
        "        # --- Application ports (interface in application/common, concrete chosen here) ---",
        "        self.email_sender = ConsoleEmailSender()",
    ]
    if include_auth:
        init_lines += [
            "",
            "        # --- Auth ---",
            "        self.jwt_manager = JWTManager(",
            "            secret_key=settings.AUTH_JWT_SECRET_KEY,",
            "            algorithm=settings.AUTH_JWT_ALGORITHM,",
            "            issuer=settings.AUTH_JWT_ISSUER,",
            "            audience=settings.AUTH_JWT_AUDIENCE,",
            "            access_token_expire_minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,",
            "            refresh_token_expire_days=settings.AUTH_REFRESH_TOKEN_EXPIRE_DAYS,",
            "        )",
            "        self.password_hasher = PasswordHasher()",
        ]
        if include_persistence:
            init_lines += [
                "        self.user_repository = SQLAlchemyUserRepository(SessionLocal)",
                "        self.refresh_token_session_repository = SQLAlchemyRefreshTokenSessionRepository(",
                "            SessionLocal,",
                "            redis_prefix=settings.REDIS_REFRESH_SESSION_PREFIX,",
                "        )",
            ]
        else:
            init_lines += [
                "        self.user_repository = InMemoryUserRepository()",
                "        self.refresh_token_session_repository = InMemoryRefreshTokenSessionRepository()",
            ]
        init_lines.append(
            "        self.token_issuer = TokenIssuer(self.jwt_manager, self.refresh_token_session_repository)"
        )
    init_lines += [
        "",
        "        # --- Repositories ---",
    ]
    if include_persistence:
        init_lines.append("        self.sample_item_repository = SQLAlchemySampleItemRepository(SessionLocal)")
    else:
        init_lines.append("        self.sample_item_repository = InMemorySampleItemRepository()")
    if include_ai:
        init_lines += [
            "",
            "        # --- AI assistant agent (None unless ENABLE_AI=true) ---",
            "        # Built before the mediator: it is injected into AskAssistantHandler.",
            "        self.assistant_agent = self._create_assistant_agent()",
        ]

    # CQRS: handlers are auto-discovered; the container only supplies services.
    services_map = [
        "                SampleItemRepository: self.sample_item_repository,",
        "                IEmailSender: self.email_sender,",
    ]
    if include_auth:
        services_map += [
            "                UserRepository: self.user_repository,",
            "                RefreshTokenSessionRepository: self.refresh_token_session_repository,",
            "                JWTManager: self.jwt_manager,",
            "                PasswordHasher: self.password_hasher,",
            "                TokenIssuer: self.token_issuer,",
        ]
    if include_ai:
        services_map.append("                Agent: self.assistant_agent,")
    init_lines += [
        "",
        "        # --- CQRS mediator: handlers discovered automatically (like .NET MediatR) ---",
        "        # register_package() scans the application package, pairs every",
        "        # XxxCommand/XxxQuery with its XxxHandler (same file), and injects handler",
        "        # constructor dependencies by type from the service map below. Adding a new",
        "        # use case needs NO change here unless it introduces a new service type.",
        "        # It also discovers XxxCommandValidator/XxxQueryValidator classes (same file)",
        "        # into self.mediator.validators, which ValidationBehavior reads from below.",
        "        self.mediator = Mediator()",
        "        self.mediator.register_package(",
        '            "__PACKAGE_NAME__.application",',
        "            services={",
        *services_map,
        "            },",
        "        )",
        "",
        "        # Pipeline behaviors run around every send(), outermost first (MediatR-style):",
        "        # every command/query is logged, then validated before its handler runs.",
        "        self.mediator.add_behavior(LoggingBehavior())",
        "        self.mediator.add_behavior(ValidationBehavior(self.mediator.validators))",
    ]

    integration_attrs = []
    if include_redis:
        integration_attrs.append("redis_client")
    if include_rabbitmq:
        integration_attrs.append("rabbitmq_publisher")
    if include_minio:
        integration_attrs.append("minio_service")
    if include_vectordb:
        integration_attrs.append("vector_db_service")
    if include_consul:
        integration_attrs.append("consul_service")
    if integration_attrs:
        init_lines += [
            "",
            "        # --- Optional integrations (created in startup()) ---",
        ]
        init_lines += [f"        self.{attr} = None" for attr in integration_attrs]

    startup_lines = []
    if include_redis:
        startup_lines += [
            "        self.redis_client = await self._track_async(",
            '            "redis", self.settings.ENABLE_REDIS, lambda: create_redis_client(self.settings)',
            "        )",
        ]
        if include_auth and include_persistence:
            startup_lines += [
                "        # Attach the Redis cache to the refresh-session repository once available.",
                "        self.refresh_token_session_repository.set_redis_client(self.redis_client)",
            ]
    if include_rabbitmq:
        startup_lines += [
            "        self.rabbitmq_publisher = await self._track_async(",
            '            "rabbitmq", self.settings.ENABLE_RABBITMQ, lambda: create_rabbitmq_publisher(self.settings)',
            "        )",
        ]
    if include_minio:
        startup_lines += [
            "        self.minio_service = await self._track_async(",
            '            "minio", self.settings.ENABLE_MINIO, lambda: create_minio_service(self.settings)',
            "        )",
        ]
    if include_vectordb:
        startup_lines += [
            "        self.vector_db_service = await self._track_async(",
            '            "vector_db", self.settings.ENABLE_VECTOR_DB, lambda: create_vector_db_service(self.settings)',
            "        )",
        ]
    if include_consul:
        startup_lines += [
            "        self.consul_service = await self._track_async(",
            '            "consul", self.settings.ENABLE_CONSUL, lambda: create_consul_service(self.settings)',
            "        )",
        ]

    shutdown_lines = []
    if include_vectordb:
        shutdown_lines += [
            "        if self.vector_db_service is not None:",
            "            await self.vector_db_service.close()",
        ]
    if include_rabbitmq:
        shutdown_lines += [
            "        if self.rabbitmq_publisher is not None:",
            "            self.rabbitmq_publisher.close()",
        ]
    if include_minio:
        shutdown_lines += [
            "        if self.minio_service is not None:",
            "            self.minio_service.close()",
        ]

    summary_lines = [f'            "database": {include_persistence},']
    if include_auth:
        summary_lines.append('            "refresh_session_store": True,')
    if include_redis:
        summary_lines.append('            "redis": self.redis_client is not None,')
    if include_rabbitmq:
        summary_lines.append('            "rabbitmq": self.rabbitmq_publisher is not None,')
    if include_minio:
        summary_lines.append('            "minio": self.minio_service is not None,')
    if include_vectordb:
        summary_lines.append('            "vector_db": self.vector_db_service is not None,')
    if include_consul:
        summary_lines.append('            "consul": self.consul_service is not None,')
    if include_ai:
        summary_lines.append('            "ai": self.assistant_agent is not None,')

    assistant_method = [
        "    def _create_assistant_agent(self):",
        '        """Build the AI agent; a misconfiguration is recorded, never fatal."""',
        "        if not self.settings.ENABLE_AI:",
        "            return None",
        "        try:",
        "            agent = create_assistant_agent(self.settings, self.sample_item_repository)",
        '            self.health_tracker.set_healthy("ai")',
        "            return agent",
        "        except Exception as exc:",
        '            self.health_tracker.set_unhealthy("ai", str(exc))',
        "            return None",
        "",
    ] if include_ai else []

    lines = [
        '"""Service container: builds services and the CQRS mediator.',
        "",
        "Instantiated once in the FastAPI lifespan and exposed as",
        "`app.state.container`. Command/query handlers (and their FluentValidation-",
        "style validators) are NOT wired here — they are discovered automatically",
        "by `Mediator.register_package()`, which injects dependencies by type from",
        "the service map below (the .NET `AddMediatR` + constructor-injection",
        "experience). LoggingBehavior and ValidationBehavior are the pipeline",
        "behaviors that wrap every dispatched command/query.",
        '"""',
        "",
        *imports,
        "",
        *app_imports,
        "",
        "",
        "class ServiceContainer:",
        "    def __init__(self, settings):",
        *init_lines,
        "",
        "    async def startup(self):",
        '        """Initialise optional integrations. Failures are recorded, not fatal."""',
        *(startup_lines or ["        return None"]),
        "",
        "    async def shutdown(self):",
        '        """Release integration resources in reverse order."""',
        *(shutdown_lines or ["        return None"]),
        "",
        "    async def _track_async(self, component: str, enabled: bool, factory):",
        '        """Run an async integration factory and record its health status."""',
        "        if not enabled:",
        "            return None",
        "        self.health_tracker.set_initializing(component)",
        "        try:",
        "            result = await factory()",
        "            if result is None:",
        '                self.health_tracker.set_unhealthy(component, "enabled but not configured")',
        "            else:",
        "                self.health_tracker.set_healthy(component)",
        "            return result",
        "        except Exception as exc:",
        "            self.health_tracker.set_unhealthy(component, str(exc))",
        "            return None",
        "",
        *assistant_method,
        "    def integration_summary(self) -> dict:",
        '        """Which optional integrations are currently connected."""',
        "        return {",
        *summary_lines,
        "        }",
    ]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Infrastructure layer — logging, seeding, integrations
# ---------------------------------------------------------------------------

def _render_logging_setup(include_opensearch: bool) -> str:
    """Loguru file logging, optionally shipping records to OpenSearch."""
    if include_opensearch:
        return dedent('''\
            """Logging bootstrap: rotating file logs plus optional OpenSearch shipping."""

            from loguru import logger

            from corewishlib.logging import OpenSearchConfig, cleanup_opensearch_logging, setup_logging, setup_opensearch_logging


            def configure_logging(settings) -> None:
                """Called once at startup, before anything else logs."""
                setup_logging(
                    service_name=settings.APP_NAME.lower().replace(" ", "-"),
                    log_dir=settings.LOG_DIR,
                    level=settings.LOG_LEVEL,
                )
                if settings.ENABLE_OPENSEARCH:
                    setup_opensearch_logging(
                        OpenSearchConfig(
                            opensearch_url=settings.OPENSEARCH_URL,
                            username=settings.OPENSEARCH_USERNAME,
                            password=settings.OPENSEARCH_PASSWORD,
                            base_index_name=settings.OPENSEARCH_INDEX_PREFIX,
                            application_name=settings.OPENSEARCH_APPLICATION_NAME,
                            verify_ssl=settings.OPENSEARCH_VERIFY_SSL,
                        )
                    )
                logger.info("Application logging configured")


            def cleanup_logging() -> None:
                """Flush pending OpenSearch batches during shutdown."""
                cleanup_opensearch_logging()
        ''')
    return dedent('''\
        """Logging bootstrap: rotating file logs via corewishlib/loguru."""

        from loguru import logger

        from corewishlib.logging import setup_logging


        def configure_logging(settings) -> None:
            """Called once at startup, before anything else logs."""
            setup_logging(
                service_name=settings.APP_NAME.lower().replace(" ", "-"),
                log_dir=settings.LOG_DIR,
                level=settings.LOG_LEVEL,
            )
            logger.info("Application logging configured")


        def cleanup_logging() -> None:
            """Nothing to clean up for file logging."""
            return None
    ''')


def _render_seeders(include_auth: bool) -> str:
    """Idempotent seeders for local development data."""
    header = dedent('''\
        """Database seeders for local development.

        Each seeder is idempotent — running `manage_db.py seed` twice is safe.
        Register new seeders in register_seeders().
        """

        from uuid import uuid4
    ''')
    if include_auth:
        return header + dedent('''\

            from corewishlib.auth import PasswordHasher
            from corewishlib.utils import utc_now_naive

            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel


            def register_seeders(registry) -> None:
                registry.register("users", seed_users)
                registry.register("sample_items", seed_sample_items)


            def seed_users(session, settings) -> None:
                """Create the default admin account from DEFAULT_ADMIN_* settings."""
                existing = session.query(UserModel).filter_by(email=settings.DEFAULT_ADMIN_EMAIL.lower()).first()
                if existing is not None:
                    return
                hasher = PasswordHasher()
                session.add(
                    UserModel(
                        id=str(uuid4()),
                        email=settings.DEFAULT_ADMIN_EMAIL.lower(),
                        full_name="Default Admin",
                        password_hash=hasher.hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                        roles=["admin", "user"],
                        is_active=True,
                        created_at=utc_now_naive(),
                        last_login_at=None,
                    )
                )


            def seed_sample_items(session, settings) -> None:
                """Insert a couple of demo items when the table is empty."""
                if session.query(SampleItemModel).count() > 0:
                    return
                session.add_all([
                    SampleItemModel(
                        id=str(uuid4()),
                        name="Starter Item",
                        description="Seeded sample item for local development",
                        tags=["seed", "demo"],
                        created_at=utc_now_naive(),
                    ),
                    SampleItemModel(
                        id=str(uuid4()),
                        name="Second Item",
                        description="Another seeded item",
                        tags=["seed"],
                        created_at=utc_now_naive(),
                    ),
                ])
        ''')
    return header + dedent('''\

        from corewishlib.utils import utc_now_naive

        from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel


        def register_seeders(registry) -> None:
            registry.register("sample_items", seed_sample_items)


        def seed_sample_items(session, settings) -> None:
            """Insert a couple of demo items when the table is empty."""
            if session.query(SampleItemModel).count() > 0:
                return
            session.add_all([
                SampleItemModel(
                    id=str(uuid4()),
                    name="Starter Item",
                    description="Seeded sample item for local development",
                    tags=["seed", "demo"],
                    created_at=utc_now_naive(),
                ),
                SampleItemModel(
                    id=str(uuid4()),
                    name="Second Item",
                    description="Another seeded item",
                    tags=["seed"],
                    created_at=utc_now_naive(),
                ),
            ])
    ''')


_INTEGRATION_REDIS = dedent('''\
    """Redis bootstrap: connects through Sentinel using corewishlib helpers."""

    from corewishlib.messaging.redis import get_redis_sentinel_client, parse_sentinel_connection_string


    async def create_redis_client(settings):
        """Return an async Redis client, or None when disabled/unconfigured."""
        if not settings.ENABLE_REDIS or not settings.REDIS_SENTINEL_CONNECTION:
            return None
        config = parse_sentinel_connection_string(settings.REDIS_SENTINEL_CONNECTION)
        _, redis_client = await get_redis_sentinel_client(config)
        return redis_client
''')


_INTEGRATION_RABBITMQ = dedent('''\
    """RabbitMQ bootstrap: publisher wired from application settings."""

    from corewishlib.messaging.rabbitmq import RabbitMQPublisher, RabbitMQSettings


    async def create_rabbitmq_publisher(settings):
        """Return a RabbitMQ publisher, or None when disabled."""
        if not settings.ENABLE_RABBITMQ:
            return None
        return RabbitMQPublisher(
            RabbitMQSettings(
                host=settings.RABBITMQ_HOST,
                port=settings.RABBITMQ_PORT,
                username=settings.RABBITMQ_USERNAME,
                password=settings.RABBITMQ_PASSWORD,
                virtual_host=settings.RABBITMQ_VHOST,
            )
        )
''')


_INTEGRATION_MINIO = dedent('''\
    """MinIO bootstrap: async object-storage service from application settings."""

    from corewishlib.storage import MinioConfig, MinioService


    async def create_minio_service(settings):
        """Return an async MinIO service, or None when disabled."""
        if not settings.ENABLE_MINIO:
            return None
        return MinioService(
            MinioConfig(
                host=settings.MINIO_HOST,
                port=settings.MINIO_PORT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                bucket_name=settings.MINIO_BUCKET_NAME,
                secure=settings.MINIO_SECURE,
            )
        )
''')


_INTEGRATION_VECTORDB = dedent('''\
    """Vector database bootstrap: supports Milvus and Weaviate backends."""

    from corewishlib.storage import MilvusVectorDBConfig, VectorDBService, WeaviateVectorDBConfig


    async def create_vector_db_service(settings):
        """Return a VectorDBService for the configured backend, or None when disabled."""
        if not settings.ENABLE_VECTOR_DB:
            return None
        if settings.VECTOR_DB_BACKEND.lower() == "weaviate":
            config = WeaviateVectorDBConfig(
                http_host=settings.WEAVIATE_HTTP_HOST,
                http_port=settings.WEAVIATE_HTTP_PORT,
                http_secure=settings.WEAVIATE_HTTP_SECURE,
                grpc_host=settings.WEAVIATE_GRPC_HOST,
                grpc_port=settings.WEAVIATE_GRPC_PORT,
                grpc_secure=settings.WEAVIATE_GRPC_SECURE,
                api_key=settings.WEAVIATE_API_KEY,
                collection_name=settings.VECTOR_DB_COLLECTION_NAME,
                dimension=settings.VECTOR_DB_DIMENSION,
                extra_fields=[{"name": "name", "dtype": "text"}, {"name": "description", "dtype": "text"}],
            )
        else:
            from pymilvus import DataType

            config = MilvusVectorDBConfig(
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT,
                user=settings.MILVUS_USER,
                password=settings.MILVUS_PASSWORD,
                collection_name=settings.VECTOR_DB_COLLECTION_NAME,
                dimension=settings.VECTOR_DB_DIMENSION,
                extra_fields=[
                    {"name": "name", "dtype": DataType.VARCHAR, "max_length": 128},
                    {"name": "description", "dtype": DataType.VARCHAR, "max_length": 512},
                ],
            )
        return VectorDBService(config)
''')


_INTEGRATION_CONSUL = dedent('''\
    """Consul bootstrap: service discovery client from application settings."""

    from corewishlib.discovery import ConsulService


    async def create_consul_service(settings):
        """Return a Consul client, or None when disabled."""
        if not settings.ENABLE_CONSUL:
            return None
        return ConsulService(host=settings.CONSUL_HOST, port=settings.CONSUL_PORT, token=settings.CONSUL_TOKEN or None)
''')


# ---------------------------------------------------------------------------
# Alembic (migrations)
# ---------------------------------------------------------------------------

def _render_alembic_env(include_auth: bool) -> str:
    """alembic/env.py wired to application settings and Base.metadata."""
    model_import = (
        "from __PACKAGE_NAME__.infrastructure.database import models  # noqa: F401"
    )
    return dedent(f'''\
        """Alembic environment.

        Reads the database URL from application settings and autogenerates
        against Base.metadata, so `manage_db.py revision` picks up model changes.
        """

        from logging.config import fileConfig

        from alembic import context
        from sqlalchemy import engine_from_config, pool

        from __PACKAGE_NAME__.infrastructure.config.settings import settings
        from __PACKAGE_NAME__.infrastructure.database.base import Base

        # Importing the models package registers every table on Base.metadata.
        {model_import}

        config = context.config
        config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

        if config.config_file_name is not None:
            fileConfig(config.config_file_name)

        target_metadata = Base.metadata


        def run_migrations_offline() -> None:
            """Generate SQL without a live database connection."""
            context.configure(
                url=config.get_main_option("sqlalchemy.url"),
                target_metadata=target_metadata,
                literal_binds=True,
                compare_type=True,
            )
            with context.begin_transaction():
                context.run_migrations()


        def run_migrations_online() -> None:
            """Run migrations against the configured database."""
            connectable = engine_from_config(
                config.get_section(config.config_ini_section, {{}}),
                prefix="sqlalchemy.",
                poolclass=pool.NullPool,
            )
            with connectable.connect() as connection:
                context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
                with context.begin_transaction():
                    context.run_migrations()


        if context.is_offline_mode():
            run_migrations_offline()
        else:
            run_migrations_online()
    ''')


def _render_initial_migration(include_auth: bool) -> str:
    """First migration creating the scaffold's tables."""
    upgrade_parts = []
    downgrade_parts = []
    if include_auth:
        upgrade_parts.append(dedent('''\
            op.create_table(
                "users",
                sa.Column("id", sa.String(length=36), nullable=False),
                sa.Column("email", sa.String(length=255), nullable=False),
                sa.Column("full_name", sa.String(length=120), nullable=False),
                sa.Column("password_hash", sa.String(length=512), nullable=False),
                sa.Column("roles", sa.JSON(), nullable=False),
                sa.Column("is_active", sa.Boolean(), nullable=False),
                sa.Column("created_at", sa.DateTime(), nullable=False),
                sa.Column("last_login_at", sa.DateTime(), nullable=True),
                sa.PrimaryKeyConstraint("id"),
            )
            op.create_index("ix_users_email", "users", ["email"], unique=True)

            op.create_table(
                "refresh_token_sessions",
                sa.Column("id", sa.String(length=64), nullable=False),
                sa.Column("user_id", sa.String(length=36), nullable=False),
                sa.Column("token_hash", sa.String(length=128), nullable=False),
                sa.Column("expires_at", sa.DateTime(), nullable=False),
                sa.Column("created_at", sa.DateTime(), nullable=False),
                sa.Column("revoked_at", sa.DateTime(), nullable=True),
                sa.PrimaryKeyConstraint("id"),
            )
            op.create_index("ix_refresh_token_sessions_user_id", "refresh_token_sessions", ["user_id"], unique=False)
        '''))
        downgrade_parts.append(dedent('''\
            op.drop_index("ix_refresh_token_sessions_user_id", table_name="refresh_token_sessions")
            op.drop_table("refresh_token_sessions")
            op.drop_index("ix_users_email", table_name="users")
            op.drop_table("users")
        '''))
    upgrade_parts.append(dedent('''\
        op.create_table(
            "sample_items",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("description", sa.String(length=500), nullable=False),
            sa.Column("tags", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    '''))
    downgrade_parts.insert(0, 'op.drop_table("sample_items")\n')

    def _indent_block(block: str) -> str:
        return "\n".join(f"    {line}" if line else "" for line in block.rstrip("\n").split("\n"))

    upgrade_body = "\n\n".join(_indent_block(part) for part in upgrade_parts)
    downgrade_body = "\n\n".join(_indent_block(part) for part in downgrade_parts)

    return (
        dedent('''\
            """initial schema

            Revision ID: 0001_initial_schema
            Revises:
            Create Date: 2026-01-01 00:00:00
            """
            from alembic import op
            import sqlalchemy as sa

            revision = "0001_initial_schema"
            down_revision = None
            branch_labels = None
            depends_on = None


            def upgrade() -> None:
        ''')
        + upgrade_body
        + "\n\n\ndef downgrade() -> None:\n"
        + downgrade_body
        + "\n"
    )


_ALEMBIC_INI = dedent('''\
    [alembic]
    script_location = alembic
    # The URL below is a fallback; env.py overrides it with settings.DATABASE_URL.
    sqlalchemy.url = sqlite:///./__PACKAGE_NAME__.db

    [loggers]
    keys = root,sqlalchemy,alembic

    [handlers]
    keys = console

    [formatters]
    keys = generic

    [logger_root]
    level = WARN
    handlers = console

    [logger_sqlalchemy]
    level = WARN
    handlers =
    qualname = sqlalchemy.engine

    [logger_alembic]
    level = INFO
    handlers = console
    qualname = alembic

    [handler_console]
    class = StreamHandler
    args = (sys.stderr,)
    level = NOTSET
    formatter = generic

    [formatter_generic]
    format = %(levelname)-5.5s [%(name)s] %(message)s
''')


_ALEMBIC_SCRIPT_MAKO = dedent('''\
    """${message}

    Revision ID: ${up_revision}
    Revises: ${down_revision | comma,n}
    Create Date: ${create_date}
    """
    from alembic import op
    import sqlalchemy as sa
    ${imports if imports else ""}


    revision = ${repr(up_revision)}
    down_revision = ${repr(down_revision)}
    branch_labels = ${repr(branch_labels)}
    depends_on = ${repr(depends_on)}


    def upgrade() -> None:
        ${upgrades if upgrades else "pass"}


    def downgrade() -> None:
        ${downgrades if downgrades else "pass"}
''')


_MANAGE_DB_SCRIPT = dedent('''\
    """Database management CLI: migrations and seeding.

    Usage:
        python scripts/manage_db.py upgrade                 # apply all migrations
        python scripts/manage_db.py downgrade               # revert one revision
        python scripts/manage_db.py revision "add_orders"   # autogenerate a migration
        python scripts/manage_db.py seed [--name users]     # run (selected) seeders
    """

    import argparse
    import sys
    from pathlib import Path

    # Make the src/ layout importable when running without an installed package.
    project_root = Path(__file__).resolve().parent.parent
    src_path = project_root / "src"
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

    from corewishlib.database import (
        MigrationConfig,
        SeederRegistry,
        create_migration,
        downgrade_database,
        upgrade_database,
    )

    from __PACKAGE_NAME__.infrastructure.config.settings import settings
    from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal
    from __PACKAGE_NAME__.infrastructure.seeding.seeders import register_seeders


    def build_parser() -> argparse.ArgumentParser:
        parser = argparse.ArgumentParser(description="Manage database migrations and seeders.")
        subparsers = parser.add_subparsers(dest="command", required=True)
        upgrade_parser = subparsers.add_parser("upgrade", help="Apply migrations up to a revision.")
        upgrade_parser.add_argument("--revision", default="head")
        downgrade_parser = subparsers.add_parser("downgrade", help="Revert migrations down to a revision.")
        downgrade_parser.add_argument("--revision", default="-1")
        revision_parser = subparsers.add_parser("revision", help="Autogenerate a new migration.")
        revision_parser.add_argument("message")
        seed_parser = subparsers.add_parser("seed", help="Run registered seeders.")
        seed_parser.add_argument("--name", action="append", dest="names", help="Run only the named seeder(s).")
        return parser


    def main(argv=None) -> int:
        parser = build_parser()
        args = parser.parse_args(argv)
        migration_config = MigrationConfig(
            config_path=str(project_root / "alembic.ini"),
            script_location=str(project_root / "alembic"),
            db_url=settings.DATABASE_URL,
        )

        if args.command == "upgrade":
            upgrade_database(migration_config, revision=args.revision)
            print("Database upgraded")
            return 0
        if args.command == "downgrade":
            downgrade_database(migration_config, revision=args.revision)
            print("Database downgraded")
            return 0
        if args.command == "revision":
            create_migration(migration_config, message=args.message, autogenerate=True)
            print("Migration created")
            return 0
        if args.command == "seed":
            registry = SeederRegistry()
            register_seeders(registry)
            with SessionLocal() as session:
                registry.run(session, names=args.names, settings=settings)
                session.commit()
            print("Seeders completed")
            return 0

        parser.error(f"Unsupported command: {args.command}")
        return 1


    if __name__ == "__main__":
        raise SystemExit(main())
''')


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def _render_conftest(include_persistence: bool, include_ai: bool = False) -> str:
    """Pytest fixtures: isolated client, throwaway DB, integrations forced off."""
    if include_persistence:
        return dedent('''\
            """Shared pytest fixtures.

            Environment overrides happen *before* application modules are imported,
            so the test run uses a throwaway SQLite database and never touches
            real infrastructure.
            """

            import os
            import sys
            from pathlib import Path

            # Make the src/ layout importable when tests run without an installed package.
            sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

            # Point the app at a throwaway SQLite database for the whole test session.
            TEST_DB_PATH = Path(__file__).resolve().parent / "test_database.db"
            os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

            # Force optional integrations off so tests never reach real infrastructure.
            for _flag in (
                "ENABLE_REDIS", "ENABLE_RABBITMQ", "ENABLE_MINIO", "ENABLE_VECTOR_DB",
                "ENABLE_CONSUL", "ENABLE_OPENSEARCH", "ENABLE_TRACING", "ENABLE_AI",
            ):
                os.environ[_flag] = "false"

            import pytest
            from fastapi.testclient import TestClient

            from __PACKAGE_NAME__.api.app import create_app
            from __PACKAGE_NAME__.infrastructure.database import models  # noqa: F401  (registers all tables)
            from __PACKAGE_NAME__.infrastructure.database.base import Base
            from __PACKAGE_NAME__.infrastructure.database.session import engine


            @pytest.fixture(scope="session")
            def client():
                """HTTP client with the app lifespan (startup/shutdown) running."""
                Base.metadata.create_all(bind=engine)
                try:
                    with TestClient(create_app()) as test_client:
                        yield test_client
                finally:
                    Base.metadata.drop_all(bind=engine)
                    engine.dispose()
                    TEST_DB_PATH.unlink(missing_ok=True)
        ''')
    return dedent('''\
        """Shared pytest fixtures.

        Environment overrides happen *before* application modules are imported,
        so tests never reach real infrastructure.
        """

        import os
        import sys
        from pathlib import Path

        # Make the src/ layout importable when tests run without an installed package.
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

        # Force optional integrations off so tests never reach real infrastructure.
        for _flag in (
            "ENABLE_REDIS", "ENABLE_RABBITMQ", "ENABLE_MINIO", "ENABLE_VECTOR_DB",
            "ENABLE_CONSUL", "ENABLE_OPENSEARCH", "ENABLE_TRACING", "ENABLE_AI",
        ):
            os.environ[_flag] = "false"

        import pytest
        from fastapi.testclient import TestClient

        from __PACKAGE_NAME__.api.app import create_app


        @pytest.fixture(scope="session")
        def client():
            """HTTP client with the app lifespan (startup/shutdown) running."""
            with TestClient(create_app()) as test_client:
                yield test_client
    ''')


_TEST_SYSTEM = dedent('''\
    """Smoke tests for the built-in health and system endpoints."""


    def test_health_endpoint(client):
        response = client.get("/health")
        assert response.status_code == 200


    def test_system_info(client):
        response = client.get("/api/v1/system/info")
        assert response.status_code == 200
        body = response.json()
        assert body["success"] is True
        assert "integrations" in body["data"]
''')


_TEST_AUTH = dedent('''\
    """End-to-end test of the register -> login -> me auth flow."""


    def test_register_login_me(client):
        credentials = {
            "email": "tester@example.com",
            "password": "Sup3rSecret!",
            "full_name": "Test User",
        }

        register = client.post("/api/v1/auth/register", json=credentials)
        assert register.status_code == 200

        login = client.post(
            "/api/v1/auth/login",
            json={"email": credentials["email"], "password": credentials["password"]},
        )
        assert login.status_code == 200
        tokens = login.json()["data"]
        assert tokens["access_token"]
        assert tokens["refresh_token"]

        me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert me.status_code == 200
        assert me.json()["data"]["email"] == credentials["email"]


    def test_login_rejects_wrong_password(client):
        credentials = {
            "email": "wrongpass@example.com",
            "password": "Sup3rSecret!",
            "full_name": "Wrong Pass",
        }
        client.post("/api/v1/auth/register", json=credentials)

        login = client.post(
            "/api/v1/auth/login",
            json={"email": credentials["email"], "password": "not-the-password"},
        )
        assert login.status_code == 401
''')


def _render_test_sample_items(include_auth: bool) -> str:
    """Sample-items tests; the auth variant also checks authentication and role guards."""
    if include_auth:
        return dedent('''\
            """Tests for the sample-items endpoints (authentication + role checks)."""


            def _auth_headers(client) -> dict:
                """Register (idempotent) and log in a regular user, returning Bearer headers."""
                credentials = {
                    "email": "items@example.com",
                    "password": "Sup3rSecret!",
                    "full_name": "Items Tester",
                }
                client.post("/api/v1/auth/register", json=credentials)
                login = client.post(
                    "/api/v1/auth/login",
                    json={"email": credentials["email"], "password": credentials["password"]},
                )
                token = login.json()["data"]["access_token"]
                return {"Authorization": f"Bearer {token}"}


            def test_list_requires_authentication(client):
                response = client.get("/api/v1/sample-items")
                assert response.status_code == 401


            def test_list_sample_items(client):
                response = client.get("/api/v1/sample-items", headers=_auth_headers(client))
                assert response.status_code == 200
                body = response.json()
                assert body["success"] is True
                assert "items" in body["data"]


            def test_create_requires_privileged_role(client):
                # Registered users get the plain "user" role; POST needs admin/editor.
                response = client.post(
                    "/api/v1/sample-items",
                    json={"name": "Forbidden Item", "description": "", "tags": []},
                    headers=_auth_headers(client),
                )
                assert response.status_code == 403
        ''')
    return dedent('''\
        """Tests for the sample-items endpoints (full CRUD flow)."""


        def test_full_crud_flow(client):
            # Create
            created = client.post(
                "/api/v1/sample-items",
                json={"name": "First Item", "description": "demo", "tags": ["demo"]},
            )
            assert created.status_code == 200
            item_id = created.json()["data"]["id"]

            # List contains it
            listed = client.get("/api/v1/sample-items")
            assert listed.status_code == 200
            ids = [item["id"] for item in listed.json()["data"]["items"]]
            assert item_id in ids

            # Update
            updated = client.put(
                f"/api/v1/sample-items/{item_id}",
                json={"name": "Renamed Item", "description": "changed", "tags": ["edited"]},
            )
            assert updated.status_code == 200
            assert updated.json()["data"]["name"] == "Renamed Item"

            # Delete, then it is gone
            deleted = client.delete(f"/api/v1/sample-items/{item_id}")
            assert deleted.status_code == 200
            assert client.get(f"/api/v1/sample-items/{item_id}").status_code == 404


        def test_get_missing_item_returns_404(client):
            response = client.get("/api/v1/sample-items/does-not-exist")
            assert response.status_code == 404
    ''')


# ---------------------------------------------------------------------------
# Root files, Docker, devcontainer
# ---------------------------------------------------------------------------

_GITIGNORE = dedent('''\
    .venv/
    __pycache__/
    *.pyc
    .pytest_cache/
    .mypy_cache/
    .ruff_cache/
    .coverage
    htmlcov/
    .env
    dist/
    build/
    logs/
    downloads/
    *.db
    *.sqlite3
''')


_MAIN_PY = dedent('''\
    """Uvicorn entry point.

    Run locally with:  uvicorn main:app --reload
    """

    import sys
    from pathlib import Path

    # Make the src/ layout importable when running without an installed package.
    project_root = Path(__file__).parent
    src_path = project_root / "src"
    if str(src_path) not in sys.path:
        sys.path.insert(0, str(src_path))

    from __PACKAGE_NAME__.api.app import create_app
    from __PACKAGE_NAME__.infrastructure.config.settings import settings

    app = create_app()


    if __name__ == "__main__":
        import uvicorn

        uvicorn.run(
            "main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower(),
        )
''')


def _render_dockerfile(include_persistence: bool) -> str:
    """Slim production image; local development uses compose or uvicorn --reload."""
    copy_lines = [
        "COPY pyproject.toml README.md ./",
        "COPY src ./src",
    ]
    if include_persistence:
        copy_lines += [
            "COPY alembic.ini ./",
            "COPY alembic ./alembic",
            "COPY scripts ./scripts",
        ]
    copy_lines.append("COPY main.py ./")
    copy_block = "\n".join(copy_lines)
    return dedent(f"""\
        FROM python:3.12-slim

        # Keep containers predictable: no .pyc files, unbuffered logs.
        ENV PYTHONDONTWRITEBYTECODE=1 \\
            PYTHONUNBUFFERED=1

        WORKDIR /app

        # Copy only what the service needs at runtime.
        {copy_block}

        RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir .

        EXPOSE 8000

        CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
    """)


_DOCKERIGNORE = dedent('''\
    .git
    .venv
    __pycache__
    *.pyc
    *.db
    *.sqlite3
    logs
    downloads
    .mypy_cache
    .pytest_cache
    .ruff_cache
    .coverage
    htmlcov
''')


_DOCKER_COMPOSE = dedent('''\
    services:
      api:
        build:
          context: .
        ports:
          - "8000:8000"
        env_file:
          - .env
        # Mount the workspace for live-reload during development.
        volumes:
          - ./:/app
        command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
''')


_DEVCONTAINER_JSON = dedent('''\
    {
      "name": "__SERVICE_NAME__",
      "build": {
        "dockerfile": "Dockerfile",
        "context": ".."
      },
      "workspaceFolder": "/workspace",
      "remoteUser": "vscode",
      "forwardPorts": [8000],
      "postCreateCommand": "pip install -e .[dev]",
      "customizations": {
        "vscode": {
          "extensions": [
            "ms-python.python",
            "ms-python.vscode-pylance",
            "charliermarsh.ruff"
          ]
        }
      }
    }
''')


_DEVCONTAINER_DOCKERFILE = dedent('''\
    FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

    WORKDIR /workspace
''')


# ---------------------------------------------------------------------------
# Assembly
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# AI assistant feature slice (opt-in via --ai)
# ---------------------------------------------------------------------------

_ASSISTANT_DTO = dedent('''\
    """Assistant feature DTOs (the HTTP request/response shapes)."""

    from pydantic import BaseModel, Field


    class AskAssistantDTO(BaseModel):
        """Request body for POST /assistant/ask."""

        question: str = Field(min_length=1, max_length=4000)


    class AssistantAnswerDTO(BaseModel):
        """What the assistant answered, plus a small audit trail."""

        answer: str
        # Names of the tools the agent called while answering.
        tools_used: list[str] = []
        # False when the model stopped early (token limit, refusal, tool-loop limit).
        completed: bool = True
''')


_ASSISTANT_TOOLS = dedent('''\
    """Tools the assistant agent may call (LLM "function calling").

    Each @tool function is described to the model through its signature and
    docstring; the model decides when to call it and the agent runs it.
    .NET analogy: Semantic Kernel plugin functions ([KernelFunction]).

    Guidelines:
      - The docstring is the model's only documentation: say what the tool
        returns and when to use it.
      - Tools are application code: they go through the same repository ports
        as every other use case, never around them.
      - Expose read-only tools first. Before adding a tool that changes data,
        decide who is allowed to trigger it and check that inside the tool.
    """

    from corewishlib.ai import Tool, ToolError, tool

    from __PACKAGE_NAME__.application.sample_item.dto import to_sample_item_dto
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


    def build_assistant_tools(sample_items: SampleItemRepository) -> list[Tool]:
        """Create the assistant's tool set, bound to the repositories it needs."""

        @tool
        async def list_sample_items() -> list[dict]:
            """List every sample item with its id, name, description and tags.

            Use this to answer questions about which items exist or to find an item's id.
            """
            return [to_sample_item_dto(item).model_dump(mode="json") for item in await sample_items.list_all()]

        @tool
        async def get_sample_item(item_id: str) -> dict:
            """Fetch one sample item by its id.

            Args:
                item_id: The item's id, exactly as returned by list_sample_items.
            """
            item = await sample_items.get_by_id(item_id)
            if item is None:
                # ToolError text is sent back to the model so it can correct itself.
                raise ToolError(f"No sample item has the id {item_id!r}")
            return to_sample_item_dto(item).model_dump(mode="json")

        return [list_sample_items, get_sample_item]
''')


_ASK_ASSISTANT_COMMAND = dedent('''\
    """Ask-assistant use case: answer a question with the tool-calling agent."""

    from dataclasses import dataclass

    from loguru import logger

    from corewishlib.ai import Agent
    from corewishlib.cqrs import Command
    from corewishlib.exceptions import ServiceUnavailableException
    from corewishlib.validation import Validator

    from __PACKAGE_NAME__.application.assistant.dto import AssistantAnswerDTO


    @dataclass(slots=True)
    class AskAssistantCommand(Command):
        question: str


    class AskAssistantCommandValidator(Validator):
        """Discovered automatically (naming convention), like every other validator."""

        def __init__(self):
            super().__init__()
            self.rule_for("question", lambda c: c.question).not_empty().max_length(4000)


    class AskAssistantHandler:
        def __init__(self, agent: Agent):
            # The container injects None while ENABLE_AI=false (or when the
            # provider could not be configured) - handled in handle().
            self._agent = agent

        async def handle(self, command: AskAssistantCommand) -> AssistantAnswerDTO:
            """Run the agent loop: the model may call tools before it answers."""
            if self._agent is None:
                raise ServiceUnavailableException("The AI assistant is not enabled")
            try:
                result = await self._agent.run(command.question)
            except Exception as exc:
                # Provider outage, bad credentials, rate limit... -> 503, details in the log only.
                logger.exception(f"AI provider request failed: {exc}")
                raise ServiceUnavailableException("The AI assistant is temporarily unavailable") from exc
            return AssistantAnswerDTO(
                answer=result.output,
                tools_used=[execution.name for execution in result.tool_executions],
                completed=result.completed,
            )
''')


_INTEGRATION_ASSISTANT_AGENT = dedent('''\
    """AI assistant bootstrap: chooses the model provider and builds the agent.

    The rest of the application only sees `corewishlib.ai.Agent`; switching
    between Claude and an OpenAI-compatible server is a settings change.
    """

    from corewishlib.ai import Agent, AnthropicChatModel, OpenAIChatModel

    from __PACKAGE_NAME__.application.assistant.tools import build_assistant_tools
    from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository

    SYSTEM_PROMPT = (
        "You are the assistant of the __SERVICE_NAME__ service. "
        "Answer questions about its sample items. Use the available tools to look data up "
        "instead of guessing, and say so plainly when the data does not contain the answer."
    )


    def create_assistant_agent(settings, sample_items: SampleItemRepository) -> Agent:
        """Build the tool-calling agent from settings (see the AI_* variables in .env)."""
        if settings.AI_PROVIDER == "openai":
            # OpenAI, or any OpenAI-compatible endpoint (vLLM, Ollama, a gateway) via AI_BASE_URL.
            model = OpenAIChatModel(
                settings.AI_MODEL,
                api_key=settings.AI_API_KEY or None,
                base_url=settings.AI_BASE_URL or None,
            )
        else:
            # Claude. With an empty AI_API_KEY the SDK reads ANTHROPIC_API_KEY itself.
            model = AnthropicChatModel(settings.AI_MODEL, api_key=settings.AI_API_KEY or None)

        return Agent(
            model=model,
            tools=build_assistant_tools(sample_items),
            system_prompt=SYSTEM_PROMPT,
            max_iterations=settings.AI_MAX_ITERATIONS,
            name="assistant",
        )
''')


def _render_route_ask_assistant(include_auth: bool) -> str:
    """POST /assistant/ask route file; guarded when auth is enabled."""
    lines = [
        '"""POST /assistant/ask - ask the AI assistant a question."""',
        "",
        "from fastapi import APIRouter, Request",
        "",
        "from corewishlib.responses import success_response",
        "",
    ]
    if include_auth:
        lines.append("from __PACKAGE_NAME__.api.dependencies.authorization import authorized")
    lines += [
        "from __PACKAGE_NAME__.application.assistant.commands.ask_assistant import AskAssistantCommand",
        "from __PACKAGE_NAME__.application.assistant.dto import AskAssistantDTO",
        "",
        'router = APIRouter(prefix="/assistant", tags=["assistant"])',
        "",
        "",
        '@router.post("/ask", dependencies=[authorized()])' if include_auth else '@router.post("/ask")',
        "async def ask_assistant(payload: AskAssistantDTO, request: Request):",
        '    """Answer a question; the agent may call application tools on the way."""',
        "    command = AskAssistantCommand(question=payload.question)",
        "    answer = await request.app.state.container.mediator.send(command)",
        '    return success_response(message="Assistant answered", data=answer.model_dump())',
    ]
    return "\n".join(lines) + "\n"


def _render_test_assistant(include_auth: bool) -> str:
    """Assistant tests: scripted model (no network) + the disabled-endpoint contract."""
    if include_auth:
        http_test = dedent('''\
            def test_endpoint_requires_authentication(client):
                response = client.post("/api/v1/assistant/ask", json={"question": "hi"})
                assert response.status_code == 401
        ''')
    else:
        http_test = dedent('''\
            def test_endpoint_reports_unavailable_while_disabled(client):
                # conftest forces ENABLE_AI=false, so no agent is configured.
                response = client.post("/api/v1/assistant/ask", json={"question": "hi"})
                assert response.status_code == 503
        ''')
    return dedent('''\
        """Tests for the AI assistant use case.

        No real model is called: ScriptedChatModel replays a fixed conversation,
        so the test exercises the real tools, repository and handler.
        """

        import asyncio

        from corewishlib.ai import Agent, ScriptedChatModel, ToolCall

        from __PACKAGE_NAME__.application.assistant.commands.ask_assistant import AskAssistantCommand, AskAssistantHandler
        from __PACKAGE_NAME__.application.assistant.tools import build_assistant_tools


        def test_assistant_answers_using_tools(client):
            repository = client.app.state.container.sample_item_repository
            model = ScriptedChatModel([
                ToolCall(id="call_1", name="list_sample_items"),   # turn 1: the model asks for data
                "There are no surprises in the catalogue.",         # turn 2: its final answer
            ])
            handler = AskAssistantHandler(Agent(model, tools=build_assistant_tools(repository)))

            answer = asyncio.run(handler.handle(AskAssistantCommand(question="What items exist?")))

            assert answer.completed is True
            assert answer.tools_used == ["list_sample_items"]
            assert answer.answer == "There are no surprises in the catalogue."
            # The tool result was sent back to the model before it answered.
            assert model.calls[1][-1].role == "tool"


    ''') + http_test


def get_templates(
    include_docker: bool = False,
    include_devcontainer: bool = False,
    include_persistence: bool = True,
    include_auth: bool = True,
    include_redis: bool = True,
    include_rabbitmq: bool = True,
    include_minio: bool = True,
    include_vectordb: bool = True,
    include_consul: bool = True,
    include_opensearch: bool = True,
    include_tracing: bool = True,
    include_ai: bool = False,
) -> dict:
    """Build the {relative_path: file_content} mapping for the selected features."""
    templates: dict = {}

    # --- Root files -------------------------------------------------------
    templates[".gitignore"] = _GITIGNORE
    templates[".env.example"] = _render_env_example(
        include_persistence, include_auth, include_redis, include_rabbitmq,
        include_minio, include_vectordb, include_consul, include_opensearch, include_tracing, include_ai,
    )
    templates["README.md"] = _render_readme(
        include_persistence, include_auth, include_redis, include_rabbitmq,
        include_minio, include_vectordb, include_consul, include_opensearch, include_tracing,
        include_docker, include_devcontainer, include_ai,
    )
    templates["pyproject.toml"] = _render_pyproject(
        include_persistence, include_auth, include_redis, include_rabbitmq,
        include_minio, include_vectordb, include_consul, include_opensearch, include_tracing, include_ai,
    )
    templates["main.py"] = _MAIN_PY

    # --- Package skeleton (one docstring-only __init__ per layer) ----------
    templates.update({
        "src/__PACKAGE_NAME__/__init__.py": '"""__SERVICE_NAME__ package."""\n',
        "src/__PACKAGE_NAME__/api/__init__.py": '"""API layer: FastAPI app, routes, dependencies, websockets."""\n',
        "src/__PACKAGE_NAME__/api/routes/__init__.py": '"""HTTP routes — one folder per feature, one file per endpoint (auto-registered)."""\n',
        "src/__PACKAGE_NAME__/api/websockets/__init__.py": '"""Websocket modules (auto-registered)."""\n',
        "src/__PACKAGE_NAME__/api/dependencies/__init__.py": '"""FastAPI dependencies (auth, authorization)."""\n',
        "src/__PACKAGE_NAME__/application/__init__.py": '"""Application layer: one folder per entity, CQRS inside (commands/ + queries/)."""\n',
        "src/__PACKAGE_NAME__/application/common/__init__.py": '"""Cross-feature application code (service ports/interfaces)."""\n',
        "src/__PACKAGE_NAME__/application/sample_item/__init__.py": '"""SampleItem feature slice: DTOs plus its commands and queries."""\n',
        "src/__PACKAGE_NAME__/application/sample_item/commands/__init__.py": '"""SampleItem commands (write side)."""\n',
        "src/__PACKAGE_NAME__/application/sample_item/queries/__init__.py": '"""SampleItem queries (read side)."""\n',
        "src/__PACKAGE_NAME__/domain/__init__.py": '"""Domain layer: entities and repository contracts (framework-free)."""\n',
        "src/__PACKAGE_NAME__/domain/entities/__init__.py": '"""Domain entities."""\n',
        "src/__PACKAGE_NAME__/domain/repositories/__init__.py": '"""Repository contracts implemented by infrastructure."""\n',
        "src/__PACKAGE_NAME__/infrastructure/__init__.py": '"""Infrastructure layer: config, database, logging, integrations."""\n',
        "src/__PACKAGE_NAME__/infrastructure/bootstrap/__init__.py": '"""Service container bootstrap."""\n',
        "src/__PACKAGE_NAME__/infrastructure/config/__init__.py": '"""Application settings."""\n',
        "src/__PACKAGE_NAME__/infrastructure/logging/__init__.py": '"""Logging setup."""\n',
        "src/__PACKAGE_NAME__/infrastructure/repositories/__init__.py": '"""Repository implementations."""\n',
    })

    # --- API layer (one folder per feature, one file per endpoint) ---------
    templates["src/__PACKAGE_NAME__/api/app.py"] = _render_app_py(include_tracing)
    templates.update({
        "src/__PACKAGE_NAME__/api/routes/sample_item/__init__.py": '"""SampleItem endpoints — one file per endpoint."""\n',
        "src/__PACKAGE_NAME__/api/routes/sample_item/create_sample_item.py": _render_route_create_sample_item(include_auth),
        "src/__PACKAGE_NAME__/api/routes/sample_item/update_sample_item.py": _render_route_update_sample_item(include_auth),
        "src/__PACKAGE_NAME__/api/routes/sample_item/delete_sample_item.py": _render_route_delete_sample_item(include_auth),
        "src/__PACKAGE_NAME__/api/routes/sample_item/get_sample_item.py": _render_route_get_sample_item(include_auth),
        "src/__PACKAGE_NAME__/api/routes/sample_item/list_sample_items.py": _render_route_list_sample_items(include_auth),
        "src/__PACKAGE_NAME__/api/routes/system/__init__.py": '"""System endpoints — one file per endpoint."""\n',
        "src/__PACKAGE_NAME__/api/routes/system/info.py": _ROUTE_SYSTEM_INFO,
    })
    templates["src/__PACKAGE_NAME__/api/websockets/notifications.py"] = _WEBSOCKET_NOTIFICATIONS

    # --- Application + domain layers (CQRS: one file per use case) ---------
    templates["src/__PACKAGE_NAME__/application/common/interfaces.py"] = _APPLICATION_INTERFACES
    templates["src/__PACKAGE_NAME__/application/sample_item/dto.py"] = _SAMPLE_ITEM_DTO
    templates["src/__PACKAGE_NAME__/application/sample_item/commands/create_sample_item.py"] = _CREATE_SAMPLE_ITEM_COMMAND
    templates["src/__PACKAGE_NAME__/application/sample_item/commands/update_sample_item.py"] = _UPDATE_SAMPLE_ITEM_COMMAND
    templates["src/__PACKAGE_NAME__/application/sample_item/commands/delete_sample_item.py"] = _DELETE_SAMPLE_ITEM_COMMAND
    templates["src/__PACKAGE_NAME__/application/sample_item/queries/get_sample_item.py"] = _GET_SAMPLE_ITEM_QUERY
    templates["src/__PACKAGE_NAME__/application/sample_item/queries/list_sample_items.py"] = _LIST_SAMPLE_ITEMS_QUERY
    templates["src/__PACKAGE_NAME__/domain/entities/sample_item.py"] = _SAMPLE_ITEM_ENTITY
    templates["src/__PACKAGE_NAME__/domain/repositories/sample_item_repository.py"] = _SAMPLE_ITEM_REPOSITORY_CONTRACT

    # --- Infrastructure: config, logging, container ------------------------
    templates["src/__PACKAGE_NAME__/infrastructure/config/settings.py"] = _render_settings(
        include_persistence, include_auth, include_redis, include_rabbitmq,
        include_minio, include_vectordb, include_consul, include_opensearch, include_tracing, include_ai,
    )
    templates["src/__PACKAGE_NAME__/infrastructure/logging/setup.py"] = _render_logging_setup(include_opensearch)
    templates["src/__PACKAGE_NAME__/infrastructure/services/__init__.py"] = (
        '"""Concrete implementations (adapters) of the application service ports."""\n'
    )
    templates["src/__PACKAGE_NAME__/infrastructure/services/console_email_sender.py"] = _CONSOLE_EMAIL_SENDER
    templates["src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py"] = _render_container(
        include_persistence, include_auth, include_redis, include_rabbitmq,
        include_minio, include_vectordb, include_consul, include_ai,
    )

    # --- Tests --------------------------------------------------------------
    templates["tests/conftest.py"] = _render_conftest(include_persistence, include_ai)
    templates["tests/test_system.py"] = _TEST_SYSTEM
    templates["tests/test_sample_items.py"] = _render_test_sample_items(include_auth)

    # --- Auth feature slice ---------------------------------------------------
    if include_auth:
        templates.update({
            "src/__PACKAGE_NAME__/api/dependencies/auth.py": _AUTH_DEPENDENCY,
            "src/__PACKAGE_NAME__/api/dependencies/authorization.py": _AUTHORIZATION_HELPERS,
            "src/__PACKAGE_NAME__/api/routes/user/__init__.py": '"""User/auth endpoints — one file per endpoint."""\n',
            "src/__PACKAGE_NAME__/api/routes/user/register_user.py": _ROUTE_USER_REGISTER,
            "src/__PACKAGE_NAME__/api/routes/user/login.py": _ROUTE_USER_LOGIN,
            "src/__PACKAGE_NAME__/api/routes/user/refresh_tokens.py": _ROUTE_USER_REFRESH,
            "src/__PACKAGE_NAME__/api/routes/user/logout.py": _ROUTE_USER_LOGOUT,
            "src/__PACKAGE_NAME__/api/routes/user/me.py": _ROUTE_USER_ME,
            "src/__PACKAGE_NAME__/api/routes/system/admin_only.py": _ROUTE_SYSTEM_ADMIN_ONLY,
            "src/__PACKAGE_NAME__/application/user/dto.py": _AUTH_DTO,
            "src/__PACKAGE_NAME__/application/user/commands/register_user.py": _REGISTER_USER_COMMAND,
            "src/__PACKAGE_NAME__/application/user/commands/login.py": _LOGIN_COMMAND,
            "src/__PACKAGE_NAME__/application/user/commands/refresh_tokens.py": _REFRESH_TOKENS_COMMAND,
            "src/__PACKAGE_NAME__/application/user/commands/logout.py": _LOGOUT_COMMAND,
            "src/__PACKAGE_NAME__/application/user/queries/get_current_user.py": _GET_CURRENT_USER_QUERY,
            "src/__PACKAGE_NAME__/application/user/__init__.py": '"""User feature slice: DTOs, token issuance, and its commands and queries."""\n',
            "src/__PACKAGE_NAME__/application/user/commands/__init__.py": '"""User commands (write side)."""\n',
            "src/__PACKAGE_NAME__/application/user/queries/__init__.py": '"""User queries (read side)."""\n',
            "src/__PACKAGE_NAME__/application/user/token_issuer.py": _TOKEN_ISSUER,
            "src/__PACKAGE_NAME__/domain/entities/user.py": _USER_ENTITY,
            "src/__PACKAGE_NAME__/domain/entities/refresh_token_session.py": _REFRESH_SESSION_ENTITY,
            "src/__PACKAGE_NAME__/domain/repositories/user_repository.py": _USER_REPOSITORY_CONTRACT,
            "src/__PACKAGE_NAME__/domain/repositories/refresh_token_session_repository.py": _REFRESH_SESSION_REPOSITORY_CONTRACT,
            "tests/test_auth.py": _TEST_AUTH,
        })

    # --- Persistence (database, migrations, seeding) ---------------------------
    if include_persistence:
        templates.update({
            "alembic.ini": _ALEMBIC_INI,
            "alembic/script.py.mako": _ALEMBIC_SCRIPT_MAKO,
            "alembic/env.py": _render_alembic_env(include_auth),
            "alembic/versions/README.md": "Place Alembic migration files in this directory.\n",
            "alembic/versions/0001_initial_schema.py": _render_initial_migration(include_auth),
            "scripts/manage_db.py": _MANAGE_DB_SCRIPT,
            "src/__PACKAGE_NAME__/infrastructure/database/__init__.py": '"""Database infrastructure (engine, base, models)."""\n',
            "src/__PACKAGE_NAME__/infrastructure/database/base.py": _DATABASE_BASE,
            "src/__PACKAGE_NAME__/infrastructure/database/session.py": _DATABASE_SESSION,
            "src/__PACKAGE_NAME__/infrastructure/database/models/__init__.py": _render_models_init(include_auth),
            "src/__PACKAGE_NAME__/infrastructure/database/models/sample_item_model.py": _SAMPLE_ITEM_MODEL,
            "src/__PACKAGE_NAME__/infrastructure/seeding/__init__.py": '"""Database seeders."""\n',
            "src/__PACKAGE_NAME__/infrastructure/seeding/seeders.py": _render_seeders(include_auth),
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_sample_item_repository.py": _SQLALCHEMY_SAMPLE_ITEM_REPOSITORY,
        })
        if include_auth:
            templates.update({
                "src/__PACKAGE_NAME__/infrastructure/database/models/user_model.py": _USER_MODEL,
                "src/__PACKAGE_NAME__/infrastructure/database/models/refresh_token_session_model.py": _REFRESH_SESSION_MODEL,
                "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_user_repository.py": _SQLALCHEMY_USER_REPOSITORY,
                "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_refresh_token_session_repository.py": _SQLALCHEMY_REFRESH_SESSION_REPOSITORY,
            })
    else:
        templates["src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_sample_item_repository.py"] = _IN_MEMORY_SAMPLE_ITEM_REPOSITORY
        if include_auth:
            templates.update({
                "src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_user_repository.py": _IN_MEMORY_USER_REPOSITORY,
                "src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_refresh_token_session_repository.py": _IN_MEMORY_REFRESH_SESSION_REPOSITORY,
            })

    # --- Optional integrations --------------------------------------------------
    integration_templates = {}
    if include_redis:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/redis_client.py"] = _INTEGRATION_REDIS
    if include_rabbitmq:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/rabbitmq_client.py"] = _INTEGRATION_RABBITMQ
    if include_minio:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/minio_client.py"] = _INTEGRATION_MINIO
    if include_vectordb:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/vectordb_client.py"] = _INTEGRATION_VECTORDB
    if include_consul:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/consul_client.py"] = _INTEGRATION_CONSUL
    if include_ai:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/assistant_agent.py"] = _INTEGRATION_ASSISTANT_AGENT
    if integration_templates:
        integration_templates["src/__PACKAGE_NAME__/infrastructure/integrations/__init__.py"] = (
            '"""External service integration bootstrap modules."""\n'
        )
    templates.update(integration_templates)

    # --- AI assistant feature slice (opt-in: --ai) ----------------------------------
    if include_ai:
        templates.update({
            "src/__PACKAGE_NAME__/api/routes/assistant/__init__.py": '"""AI assistant endpoints — one file per endpoint."""\n',
            "src/__PACKAGE_NAME__/api/routes/assistant/ask.py": _render_route_ask_assistant(include_auth),
            "src/__PACKAGE_NAME__/application/assistant/__init__.py": '"""Assistant feature slice: DTOs, agent tools and the ask command."""\n',
            "src/__PACKAGE_NAME__/application/assistant/commands/__init__.py": '"""Assistant commands."""\n',
            "src/__PACKAGE_NAME__/application/assistant/dto.py": _ASSISTANT_DTO,
            "src/__PACKAGE_NAME__/application/assistant/tools.py": _ASSISTANT_TOOLS,
            "src/__PACKAGE_NAME__/application/assistant/commands/ask_assistant.py": _ASK_ASSISTANT_COMMAND,
            "tests/test_assistant.py": _render_test_assistant(include_auth),
        })

    # --- Docker / devcontainer ----------------------------------------------------
    if include_docker:
        templates.update({
            ".dockerignore": _DOCKERIGNORE,
            "Dockerfile": _render_dockerfile(include_persistence),
            "docker-compose.yml": _DOCKER_COMPOSE,
        })
    if include_devcontainer:
        templates.update({
            ".devcontainer/devcontainer.json": _DEVCONTAINER_JSON,
            ".devcontainer/Dockerfile": _DEVCONTAINER_DOCKERFILE,
        })

    return templates
