"""Template definitions for the corewishlib project generator."""

from textwrap import dedent
from typing import Dict


COREWISHLIB_TEMPLATE_VERSION = "2.2.0"


def _indent_lines(lines: list[str], spaces: int = 0) -> str:
    if not lines:
        return ""
    prefix = " " * spaces
    return "\n".join(f"{prefix}{line}" if line else "" for line in lines)


def _render_env_example(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool = True,
) -> str:
    lines = [
        "APP_NAME=__SERVICE_NAME__",
        "APP_VERSION=0.1.0",
        "DEBUG=true",
        "HOST=0.0.0.0",
        "PORT=8000",
        "API_PREFIX=/api/v1",
        "LOG_LEVEL=INFO",
        "LOG_DIR=logs",
        "CORS_ORIGINS=*",
        "RATE_LIMIT_RPM=120",
    ]
    if include_persistence:
        lines.extend([
            "",
            "DATABASE_URL=sqlite:///./__PACKAGE_NAME__.db",
        ])
    if include_auth:
        lines.extend([
            "",
            "AUTH_JWT_SECRET_KEY=change-this-in-development",
            "AUTH_JWT_ALGORITHM=HS256",
            "AUTH_ACCESS_TOKEN_EXPIRE_MINUTES=30",
            "AUTH_REFRESH_TOKEN_EXPIRE_DAYS=7",
            "AUTH_JWT_ISSUER=__PACKAGE_NAME__",
            "AUTH_JWT_AUDIENCE=__PACKAGE_NAME__-clients",
            "DEFAULT_ADMIN_EMAIL=admin@example.com",
            "DEFAULT_ADMIN_PASSWORD=ChangeMe123!",
            "REDIS_REFRESH_SESSION_PREFIX=refresh_session:",
        ])
    if include_opensearch:
        lines.extend([
            "",
            "ENABLE_OPENSEARCH=false",
            "OPENSEARCH_URL=https://localhost:9200",
            "OPENSEARCH_USERNAME=admin",
            "OPENSEARCH_PASSWORD=admin",
            "OPENSEARCH_INDEX_PREFIX=__PACKAGE_NAME__-logs",
            "OPENSEARCH_APPLICATION_NAME=__PACKAGE_NAME__",
            "OPENSEARCH_VERIFY_SSL=false",
        ])
    if include_redis:
        lines.extend([
            "",
            "ENABLE_REDIS=false",
            "REDIS_SENTINEL_CONNECTION=127.0.0.1:26379,serviceName=mymaster",
        ])
    if include_rabbitmq:
        lines.extend([
            "",
            "ENABLE_RABBITMQ=false",
            "RABBITMQ_HOST=localhost",
            "RABBITMQ_PORT=5672",
            "RABBITMQ_USERNAME=guest",
            "RABBITMQ_PASSWORD=guest",
            "RABBITMQ_VHOST=/",
        ])
    if include_minio:
        lines.extend([
            "",
            "ENABLE_MINIO=false",
            "MINIO_HOST=localhost",
            "MINIO_PORT=9000",
            "MINIO_ACCESS_KEY=minioadmin",
            "MINIO_SECRET_KEY=minioadmin",
            "MINIO_BUCKET_NAME=uploads",
            "MINIO_SECURE=false",
        ])
    if include_vectordb:
        lines.extend([
            "",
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
        ])
    if include_consul:
        lines.extend([
            "",
            "ENABLE_CONSUL=false",
            "CONSUL_HOST=localhost",
            "CONSUL_PORT=8500",
            "CONSUL_TOKEN=",
        ])
    if include_tracing:
        lines.extend([
            "",
            "ENABLE_TRACING=false",
            "OTLP_ENDPOINT=http://jaeger:4317",
        ])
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
    include_tracing: bool = True,
) -> str:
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
        dependencies.extend([
            '"sqlalchemy>=2.0",',
            '"alembic>=1.13.0",',
        ])
    corewishlib_extras = ["fastapi"]
    if include_auth:
        corewishlib_extras.append("auth")
    if include_persistence:
        corewishlib_extras.extend(["database", "migrations"])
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
    dependencies.append(f'"corewishlib[{",".join(corewishlib_extras)}]>={COREWISHLIB_TEMPLATE_VERSION}",')
    dependency_block = "\n            ".join(dependencies)

    return dedent(f"""\
        [build-system]
        requires = ["setuptools>=61.0", "wheel"]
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

        [tool.setuptools.packages.find]
        where = ["src"]

        [tool.setuptools.package-dir]
        "" = "src"
    """)


def _render_settings_template(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool = True,
) -> str:
    lines = [
        "from pydantic_settings import BaseSettings, SettingsConfigDict",
        "",
        "",
        "class Settings(BaseSettings):",
        '    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")',
        "",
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
        lines.append('    DATABASE_URL: str = "sqlite:///./__PACKAGE_NAME__.db"')
    if include_auth:
        lines.extend([
            '    AUTH_JWT_SECRET_KEY: str = "change-this-in-development"',
            '    AUTH_JWT_ALGORITHM: str = "HS256"',
            "    AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30",
            "    AUTH_REFRESH_TOKEN_EXPIRE_DAYS: int = 7",
            '    AUTH_JWT_ISSUER: str = "__PACKAGE_NAME__"',
            '    AUTH_JWT_AUDIENCE: str = "__PACKAGE_NAME__-clients"',
            '    DEFAULT_ADMIN_EMAIL: str = "admin@example.com"',
            '    DEFAULT_ADMIN_PASSWORD: str = "ChangeMe123!"',
            '    REDIS_REFRESH_SESSION_PREFIX: str = "refresh_session:"',
        ])
    if include_opensearch:
        lines.extend([
            "    ENABLE_OPENSEARCH: bool = False",
            '    OPENSEARCH_URL: str = "https://localhost:9200"',
            '    OPENSEARCH_USERNAME: str = "admin"',
            '    OPENSEARCH_PASSWORD: str = "admin"',
            '    OPENSEARCH_INDEX_PREFIX: str = "__PACKAGE_NAME__-logs"',
            '    OPENSEARCH_APPLICATION_NAME: str = "__PACKAGE_NAME__"',
            "    OPENSEARCH_VERIFY_SSL: bool = False",
        ])
    if include_redis:
        lines.extend([
            "    ENABLE_REDIS: bool = False",
            '    REDIS_SENTINEL_CONNECTION: str = ""',
        ])
    if include_rabbitmq:
        lines.extend([
            "    ENABLE_RABBITMQ: bool = False",
            '    RABBITMQ_HOST: str = "localhost"',
            "    RABBITMQ_PORT: int = 5672",
            '    RABBITMQ_USERNAME: str = "guest"',
            '    RABBITMQ_PASSWORD: str = "guest"',
            '    RABBITMQ_VHOST: str = "/"',
        ])
    if include_minio:
        lines.extend([
            "    ENABLE_MINIO: bool = False",
            '    MINIO_HOST: str = "localhost"',
            "    MINIO_PORT: int = 9000",
            '    MINIO_ACCESS_KEY: str = "minioadmin"',
            '    MINIO_SECRET_KEY: str = "minioadmin"',
            '    MINIO_BUCKET_NAME: str = "uploads"',
            "    MINIO_SECURE: bool = False",
        ])
    if include_vectordb:
        lines.extend([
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
        ])
    if include_consul:
        lines.extend([
            "    ENABLE_CONSUL: bool = False",
            '    CONSUL_HOST: str = "localhost"',
            "    CONSUL_PORT: int = 8500",
            '    CONSUL_TOKEN: str = ""',
        ])
    if include_tracing:
        lines.extend([
            "    ENABLE_TRACING: bool = False",
            '    OTLP_ENDPOINT: str = "http://jaeger:4317"',
        ])
    lines.extend([
        "",
        "    @property",
        "    def cors_origins(self) -> list[str]:",
        '        if self.CORS_ORIGINS.strip() == "*":',
        '            return ["*"]',
        '        return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]',
        "",
        "",
        "settings = Settings()",
    ])
    return "\n".join(lines) + "\n"


def _render_generator_readme(
    include_persistence: bool,
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
) -> str:
    enabled_integrations = []
    if include_redis:
        enabled_integrations.append("Redis")
    if include_rabbitmq:
        enabled_integrations.append("RabbitMQ")
    if include_minio:
        enabled_integrations.append("MinIO")
    if include_vectordb:
        enabled_integrations.append("vector DB")
    if include_consul:
        enabled_integrations.append("Consul")
    if include_opensearch:
        enabled_integrations.append("OpenSearch")
    included = [
        "- sample `SampleItem` entity",
        "- `corewishlib` middleware stack",
    ]
    if enabled_integrations:
        included.append(f"- optional {', '.join(enabled_integrations)} bootstrap")
    quick_start = [
        "python -m venv .venv",
        ".venv\\Scripts\\activate",
        "python -m pip install -e .",
        "copy .env.example .env",
    ]
    if include_persistence:
        included.extend([
            "- SQLAlchemy repositories",
            "- Alembic migration setup",
            "- database seeding command",
        ])
        quick_start.extend([
            "python scripts/manage_db.py upgrade",
            "python scripts/manage_db.py seed",
        ])
    else:
        included.append("- in-memory repositories for local and lightweight service scenarios")
    if include_auth:
        included[0:0] = [
            "- JWT auth with register, login, refresh, logout, and current-user endpoints",
            "- role-based authorization helpers with `authorized(...)` and `authorize_route(...)`",
            "- sample `User` entity",
        ]
        if include_persistence:
            included.insert(1, "- persisted refresh sessions in the database, with optional Redis cache")
        else:
            included.insert(1, "- in-memory auth users and refresh-session storage")
    quick_start.append("uvicorn main:app --reload")

    sections = [
        "# __SERVICE_NAME__",
        "",
        "This project was generated with `corewishlib-api` and is designed as a development-ready onion architecture backend.",
        "",
        "- Template variant: `__TEMPLATE_VARIANT__`",
        "",
        "## Layers",
        "",
        "- `domain`: entities and repository contracts",
        "- `application`: DTOs and use-case services",
        "- `infrastructure`: integrations, logging, and implementation details",
        "- `api`: FastAPI app, routes, dependencies, and websocket registration",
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
    ]

    if include_auth:
        sections.extend([
            "",
            "## Auth Flow",
            "",
            "- `POST /api/v1/auth/register`",
            "- `POST /api/v1/auth/login`",
            "- `POST /api/v1/auth/refresh`",
            "- `POST /api/v1/auth/logout`",
            "- `GET /api/v1/auth/me`",
            "",
            "## Authorization",
            "",
            "```python",
            "from fastapi import APIRouter",
            "",
            "from __PACKAGE_NAME__.api.dependencies.authorization import authorized",
            "",
            "",
            "router = APIRouter()",
            "",
            "",
            '@router.get("/admin", dependencies=[authorized("admin")])',
            "async def admin_only():",
            '    return {"ok": True}',
            "```",
        ])
    else:
        sections.extend([
            "",
            "## Auth",
            "",
            "This template was generated with `--no-auth`, so auth endpoints, user models, and authorization helpers were intentionally left out.",
        ])

    if include_persistence:
        sections.extend([
            "",
            "## Database Commands",
            "",
            "```bash",
            "python scripts/manage_db.py upgrade",
            'python scripts/manage_db.py revision "add_orders_table"',
            "python scripts/manage_db.py seed",
            "```",
        ])
    else:
        sections.extend([
            "",
            "## Persistence",
            "",
            "This template was generated with `--no-persistence`, so it uses in-memory repositories and does not include Alembic, SQLAlchemy models, or the database management script.",
        ])

    sections.extend([
        "",
        "## Optional Local Tooling",
        "",
        "If the project was generated with `--docker`, you will also get `Dockerfile`, `.dockerignore`, and `docker-compose.yml`.",
        "",
        "If the project was generated with `--devcontainer`, you will also get a `.devcontainer/` setup for VS Code.",
        "",
    ])
    return "\n".join(sections)


def _render_sample_items_route(include_auth: bool) -> str:
    if include_auth:
        return dedent("""\
            from fastapi import APIRouter, HTTPException, Request

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.authorization import authorized
            from __PACKAGE_NAME__.application.dto.sample_item_dto import CreateSampleItemDTO


            router = APIRouter(prefix="/sample-items", tags=["sample-items"])


            @router.get("", dependencies=[authorized()])
            async def list_sample_items(request: Request):
                items = await request.app.state.container.sample_item_service.list_items()
                return success_response(
                    message="Sample items retrieved successfully",
                    data={"items": [item.model_dump() for item in items]},
                )


            @router.get("/{item_id}", dependencies=[authorized()])
            async def get_sample_item(item_id: str, request: Request):
                item = await request.app.state.container.sample_item_service.get_item(item_id)
                if item is None:
                    raise HTTPException(status_code=404, detail="Sample item not found")
                return success_response(message="Sample item retrieved successfully", data=item.model_dump())


            @router.post("", dependencies=[authorized("admin", "editor")])
            async def create_sample_item(payload: CreateSampleItemDTO, request: Request):
                item = await request.app.state.container.sample_item_service.create_item(payload)
                return success_response(message="Sample item created successfully", data=item.model_dump())
        """)
    return dedent("""\
        from fastapi import APIRouter, HTTPException, Request

        from corewishlib.responses import success_response

        from __PACKAGE_NAME__.application.dto.sample_item_dto import CreateSampleItemDTO


        router = APIRouter(prefix="/sample-items", tags=["sample-items"])


        @router.get("")
        async def list_sample_items(request: Request):
            items = await request.app.state.container.sample_item_service.list_items()
            return success_response(
                message="Sample items retrieved successfully",
                data={"items": [item.model_dump() for item in items]},
            )


        @router.get("/{item_id}")
        async def get_sample_item(item_id: str, request: Request):
            item = await request.app.state.container.sample_item_service.get_item(item_id)
            if item is None:
                raise HTTPException(status_code=404, detail="Sample item not found")
            return success_response(message="Sample item retrieved successfully", data=item.model_dump())


        @router.post("")
        async def create_sample_item(payload: CreateSampleItemDTO, request: Request):
            item = await request.app.state.container.sample_item_service.create_item(payload)
            return success_response(message="Sample item created successfully", data=item.model_dump())
    """)


def _render_system_route(include_auth: bool) -> str:
    if include_auth:
        return dedent("""\
            from fastapi import APIRouter, Request

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.authorization import authorize_route


            router = APIRouter(prefix="/system", tags=["system"])


            @router.get("/info")
            async def get_system_info(request: Request):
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


            @authorize_route(router.get, "/admin-only", roles=("admin",))
            async def admin_only():
                return success_response(message="Admin access granted", data={"authorized": True})
        """)
    return dedent("""\
        from fastapi import APIRouter, Request

        from corewishlib.responses import success_response


        router = APIRouter(prefix="/system", tags=["system"])


        @router.get("/info")
        async def get_system_info(request: Request):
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
    """)


def _render_in_memory_sample_item_repository() -> str:
    return dedent("""\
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
    """)


def _render_in_memory_user_repository() -> str:
    return dedent("""\
        from __PACKAGE_NAME__.domain.entities.user import User
        from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


        class InMemoryUserRepository(UserRepository):
            def __init__(self):
                self._users: dict[str, User] = {}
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
    """)


def _render_in_memory_refresh_token_session_repository() -> str:
    return dedent("""\
        from datetime import datetime

        from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
        from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository


        class InMemoryRefreshTokenSessionRepository(RefreshTokenSessionRepository):
            def __init__(self):
                self._sessions: dict[str, RefreshTokenSession] = {}
                self.redis_client = None

            def set_redis_client(self, redis_client) -> None:
                self.redis_client = redis_client

            async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
                self._sessions[session.id] = session
                return session

            async def get_active(self, token_id: str) -> RefreshTokenSession | None:
                session = self._sessions.get(token_id)
                if session is None or session.revoked_at is not None or session.expires_at <= datetime.utcnow():
                    return None
                return session

            async def revoke(self, token_id: str) -> bool:
                session = self._sessions.get(token_id)
                if session is None or session.revoked_at is not None:
                    return False
                session.revoked_at = datetime.utcnow()
                return True
    """)


def _render_alembic_env_sample_only() -> str:
    return dedent("""\
        from __future__ import with_statement

        from logging.config import fileConfig

        from alembic import context
        from sqlalchemy import engine_from_config, pool

        from __PACKAGE_NAME__.infrastructure.config.settings import settings
        from __PACKAGE_NAME__.infrastructure.database.base import Base
        from __PACKAGE_NAME__.infrastructure.database.models import sample_item_model


        config = context.config
        config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

        if config.config_file_name is not None:
            fileConfig(config.config_file_name)

        target_metadata = Base.metadata


        def run_migrations_offline() -> None:
            context.configure(url=config.get_main_option("sqlalchemy.url"), target_metadata=target_metadata, literal_binds=True, compare_type=True)
            with context.begin_transaction():
                context.run_migrations()


        def run_migrations_online() -> None:
            connectable = engine_from_config(config.get_section(config.config_ini_section, {}), prefix="sqlalchemy.", poolclass=pool.NullPool)
            with connectable.connect() as connection:
                context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
                with context.begin_transaction():
                    context.run_migrations()


        if context.is_offline_mode():
            run_migrations_offline()
        else:
            run_migrations_online()
    """)


def _render_sample_only_migration() -> str:
    return dedent("""\
        \"\"\"initial schema

        Revision ID: 0001_initial_schema
        Revises:
        Create Date: 2026-01-01 00:00:00
        \"\"\"
        from alembic import op
        import sqlalchemy as sa


        revision = "0001_initial_schema"
        down_revision = None
        branch_labels = None
        depends_on = None


        def upgrade() -> None:
            op.create_table(
                "sample_items",
                sa.Column("id", sa.String(length=36), nullable=False),
                sa.Column("name", sa.String(length=120), nullable=False),
                sa.Column("description", sa.String(length=500), nullable=False),
                sa.Column("tags", sa.JSON(), nullable=False),
                sa.Column("created_at", sa.DateTime(), nullable=False),
                sa.PrimaryKeyConstraint("id"),
            )


        def downgrade() -> None:
            op.drop_table("sample_items")
    """)


def _render_sample_only_seeders() -> str:
    return dedent("""\
        from datetime import datetime
        from uuid import uuid4

        from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel


        def register_seeders(registry) -> None:
            registry.register("sample_items", seed_sample_items)


        def seed_sample_items(session, settings) -> None:
            if session.query(SampleItemModel).count() > 0:
                return
            session.add_all([
                SampleItemModel(
                    id=str(uuid4()),
                    name="Starter Item",
                    description="Seeded sample item for local development",
                    tags=["seed", "demo"],
                    created_at=datetime.utcnow(),
                ),
                SampleItemModel(
                    id=str(uuid4()),
                    name="Second Item",
                    description="Another seeded item",
                    tags=["seed"],
                    created_at=datetime.utcnow(),
                ),
            ])
    """)


def _build_integration_sections(
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
) -> tuple[list[str], list[str], list[str], list[str], list[str]]:
    import_lines: list[str] = []
    startup_lines: list[str] = []
    shutdown_lines: list[str] = []
    attribute_lines: list[str] = []
    summary_lines: list[str] = []

    # Event bus is always included — zero-cost, enables decoupled domain events
    import_lines.append("from corewishlib.events import EventBus")
    startup_lines.append("        self.event_bus = EventBus()")

    if include_redis:
        import_lines.append("from __PACKAGE_NAME__.infrastructure.integrations.redis_client import create_redis_client")
        startup_lines.append('        self.redis_client = await self._track_async("redis", self.settings.ENABLE_REDIS, lambda: create_redis_client(self.settings))')
        summary_lines.append('            "redis": self.redis_client is not None,')
    else:
        startup_lines.append("        self.redis_client = None")

    if include_rabbitmq:
        import_lines.append("from __PACKAGE_NAME__.infrastructure.integrations.rabbitmq_client import create_rabbitmq_publisher")
        startup_lines.append('        self.rabbitmq_publisher = await self._track_async("rabbitmq", self.settings.ENABLE_RABBITMQ, lambda: create_rabbitmq_publisher(self.settings))')
        shutdown_lines.append("        if self.rabbitmq_publisher is not None:")
        shutdown_lines.append("            self.rabbitmq_publisher.close()")
        summary_lines.append('            "rabbitmq": self.rabbitmq_publisher is not None,')
    else:
        startup_lines.append("        self.rabbitmq_publisher = None")

    if include_minio:
        import_lines.append("from __PACKAGE_NAME__.infrastructure.integrations.minio_client import create_minio_service")
        startup_lines.append('        self.minio_service = await self._track_async("minio", self.settings.ENABLE_MINIO, lambda: create_minio_service(self.settings))')
        shutdown_lines.append("        if self.minio_service is not None:")
        shutdown_lines.append("            self.minio_service.close()")
        summary_lines.append('            "minio": self.minio_service is not None,')
    else:
        startup_lines.append("        self.minio_service = None")

    if include_vectordb:
        import_lines.append("from __PACKAGE_NAME__.infrastructure.integrations.vectordb_client import create_vector_db_service")
        startup_lines.append('        self.vector_db_service = await self._track_async("vector_db", self.settings.ENABLE_VECTOR_DB, lambda: create_vector_db_service(self.settings))')
        shutdown_lines.append("        if self.vector_db_service is not None:")
        shutdown_lines.append("            await self.vector_db_service.close()")
        summary_lines.append('            "vector_db": self.vector_db_service is not None,')
    else:
        startup_lines.append("        self.vector_db_service = None")

    if include_consul:
        import_lines.append("from __PACKAGE_NAME__.infrastructure.integrations.consul_client import create_consul_service")
        startup_lines.append('        self.consul_service = await self._track_async("consul", self.settings.ENABLE_CONSUL, lambda: create_consul_service(self.settings))')
        summary_lines.append('            "consul": self.consul_service is not None,')
    else:
        startup_lines.append("        self.consul_service = None")

    return import_lines, startup_lines, shutdown_lines, attribute_lines, summary_lines


def _render_container_no_persistence(
    include_auth: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
) -> str:
    import_lines, startup_lines, shutdown_lines, _, summary_lines = _build_integration_sections(
        include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
    )
    if include_auth and include_redis:
        startup_lines.insert(1, "        self.refresh_token_session_repository.set_redis_client(self.redis_client)")
    base_imports = [
        "from corewishlib.process import HealthTracker",
        "from __PACKAGE_NAME__.application.services.sample_item_service import SampleItemService",
        "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_sample_item_repository import InMemorySampleItemRepository",
    ]
    init_lines = [
        "        self.settings = settings",
        "        self.health_tracker = HealthTracker()",
        "        self.sample_item_repository = InMemorySampleItemRepository()",
        "        self.sample_item_service = SampleItemService(self.sample_item_repository)",
    ]
    summary_prefix = ['            "database": False,']

    if include_auth:
        base_imports = [
            "from corewishlib.auth import JWTManager, PasswordHasher",
            *base_imports,
            "from __PACKAGE_NAME__.application.services.auth_service import AuthService",
            "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_refresh_token_session_repository import InMemoryRefreshTokenSessionRepository",
            "from __PACKAGE_NAME__.infrastructure.repositories.in_memory_user_repository import InMemoryUserRepository",
        ]
        init_lines[2:2] = [
            "        self.jwt_manager = JWTManager(",
            "            secret_key=settings.AUTH_JWT_SECRET_KEY,",
            "            algorithm=settings.AUTH_JWT_ALGORITHM,",
            "            issuer=settings.AUTH_JWT_ISSUER,",
            "            audience=settings.AUTH_JWT_AUDIENCE,",
            "            access_token_expire_minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,",
            "            refresh_token_expire_days=settings.AUTH_REFRESH_TOKEN_EXPIRE_DAYS,",
            "        )",
            "        self.password_hasher = PasswordHasher()",
            "        self.user_repository = InMemoryUserRepository()",
            "        self.refresh_token_session_repository = InMemoryRefreshTokenSessionRepository()",
        ]
        init_lines.insert(-1, "        self.auth_service = AuthService(user_repository=self.user_repository, refresh_token_session_repository=self.refresh_token_session_repository, jwt_manager=self.jwt_manager, password_hasher=self.password_hasher)")
        summary_prefix.append('            "refresh_session_store": True,')

    lines = [
        *base_imports,
        *import_lines,
        "",
        "",
        "class ServiceContainer:",
        "    def __init__(self, settings):",
        *init_lines,
        "",
        "    async def startup(self):",
        *(startup_lines or ["        return None"]),
        "",
        "    async def shutdown(self):",
        *(shutdown_lines or ["        return None"]),
        "",
        "    async def _track_async(self, component: str, enabled: bool, awaitable_factory):",
        "        if not enabled:",
        "            return None",
        "        self.health_tracker.set_initializing(component)",
        "        try:",
        "            result = await awaitable_factory()",
        '            if result is None:',
        '                self.health_tracker.set_unhealthy(component, "enabled but not configured")',
        "            else:",
        "                self.health_tracker.set_healthy(component)",
        "            return result",
        "        except Exception as exc:",
        "            self.health_tracker.set_unhealthy(component, str(exc))",
        "            return None",
        "",
        "    def integration_summary(self) -> dict:",
        "        return {",
        *(summary_prefix + summary_lines),
        "        }",
    ]
    return "\n".join(lines) + "\n"


def _render_container_persistence_no_auth(
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
) -> str:
    import_lines, startup_lines, shutdown_lines, _, summary_lines = _build_integration_sections(
        include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
    )
    lines = [
        "from corewishlib.process import HealthTracker",
        "",
        "from __PACKAGE_NAME__.application.services.sample_item_service import SampleItemService",
        "from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal",
        "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_sample_item_repository import SQLAlchemySampleItemRepository",
        *import_lines,
        "",
        "",
        "class ServiceContainer:",
        "    def __init__(self, settings):",
        "        self.settings = settings",
        "        self.health_tracker = HealthTracker()",
        "        self.sample_item_repository = SQLAlchemySampleItemRepository(SessionLocal)",
        "        self.sample_item_service = SampleItemService(self.sample_item_repository)",
        "",
        "    async def startup(self):",
        *(startup_lines or ["        return None"]),
        "",
        "    async def shutdown(self):",
        *(shutdown_lines or ["        return None"]),
        "",
        "    async def _track_async(self, component: str, enabled: bool, awaitable_factory):",
        "        if not enabled:",
        "            return None",
        "        self.health_tracker.set_initializing(component)",
        "        try:",
        "            result = await awaitable_factory()",
        '            if result is None:',
        '                self.health_tracker.set_unhealthy(component, "enabled but not configured")',
        "            else:",
        "                self.health_tracker.set_healthy(component)",
        "            return result",
        "        except Exception as exc:",
        "            self.health_tracker.set_unhealthy(component, str(exc))",
        "            return None",
        "",
        "    def integration_summary(self) -> dict:",
        "        return {",
        '            "database": True,',
        *summary_lines,
        "        }",
    ]
    return "\n".join(lines) + "\n"


def _render_container_full(
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
) -> str:
    import_lines, startup_lines, shutdown_lines, _, summary_lines = _build_integration_sections(
        include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
    )
    if include_redis:
        startup_lines.insert(1, "        self.refresh_token_session_repository.set_redis_client(self.redis_client)")
    lines = [
        "from corewishlib.auth import JWTManager, PasswordHasher",
        "from corewishlib.process import HealthTracker",
        "",
        "from __PACKAGE_NAME__.application.services.auth_service import AuthService",
        "from __PACKAGE_NAME__.application.services.sample_item_service import SampleItemService",
        "from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal",
        "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_refresh_token_session_repository import SQLAlchemyRefreshTokenSessionRepository",
        "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_sample_item_repository import SQLAlchemySampleItemRepository",
        "from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository",
        *import_lines,
        "",
        "",
        "class ServiceContainer:",
        "    def __init__(self, settings):",
        "        self.settings = settings",
        "        self.health_tracker = HealthTracker()",
        "        self.jwt_manager = JWTManager(",
        "            secret_key=settings.AUTH_JWT_SECRET_KEY,",
        "            algorithm=settings.AUTH_JWT_ALGORITHM,",
        "            issuer=settings.AUTH_JWT_ISSUER,",
        "            audience=settings.AUTH_JWT_AUDIENCE,",
        "            access_token_expire_minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,",
        "            refresh_token_expire_days=settings.AUTH_REFRESH_TOKEN_EXPIRE_DAYS,",
        "        )",
        "        self.password_hasher = PasswordHasher()",
        "        self.user_repository = SQLAlchemyUserRepository(SessionLocal)",
        "        self.refresh_token_session_repository = SQLAlchemyRefreshTokenSessionRepository(",
        "            SessionLocal,",
        "            redis_client=None,",
        "            redis_prefix=settings.REDIS_REFRESH_SESSION_PREFIX,",
        "        )",
        "        self.sample_item_repository = SQLAlchemySampleItemRepository(SessionLocal)",
        "        self.auth_service = AuthService(",
        "            user_repository=self.user_repository,",
        "            refresh_token_session_repository=self.refresh_token_session_repository,",
        "            jwt_manager=self.jwt_manager,",
        "            password_hasher=self.password_hasher,",
        "        )",
        "        self.sample_item_service = SampleItemService(self.sample_item_repository)",
        "",
        "    async def startup(self):",
        *(startup_lines or ["        return None"]),
        "",
        "    async def shutdown(self):",
        *(shutdown_lines or ["        return None"]),
        "",
        "    async def _track_async(self, component: str, enabled: bool, awaitable_factory):",
        "        if not enabled:",
        "            return None",
        "        self.health_tracker.set_initializing(component)",
        "        try:",
        "            result = await awaitable_factory()",
        '            if result is None:',
        '                self.health_tracker.set_unhealthy(component, "enabled but not configured")',
        "            else:",
        "                self.health_tracker.set_healthy(component)",
        "            return result",
        "        except Exception as exc:",
        "            self.health_tracker.set_unhealthy(component, str(exc))",
        "            return None",
        "",
        "    def integration_summary(self) -> dict:",
        "        return {",
        '            "database": True,',
        '            "refresh_session_store": True,',
        *summary_lines,
        "        }",
    ]
    return "\n".join(lines) + "\n"


def _render_dockerfile(include_persistence: bool) -> str:
    copy_lines = [
        "COPY pyproject.toml README.md ./",
        "COPY src ./src",
    ]
    if include_persistence:
        copy_lines.extend([
            "COPY alembic.ini ./",
            "COPY alembic ./alembic",
            "COPY scripts ./scripts",
        ])
    copy_lines.append("COPY main.py ./")
    copy_block = "\n".join(copy_lines)
    return dedent(f"""\
        FROM python:3.11-slim

        WORKDIR /app

        {copy_block}

        RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -e .

        EXPOSE 8000

        CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
    """)


def _render_app_py(include_tracing: bool = True) -> str:
    tracing_import = (
        "\nfrom corewishlib.tracing import TracingConfig, TracingMiddleware, setup_tracing"
        if include_tracing else ""
    )
    tracing_lifespan = (
        "\n    if settings.ENABLE_TRACING:\n"
        "        setup_tracing(TracingConfig(\n"
        "            service_name=settings.APP_NAME,\n"
        "            service_version=settings.APP_VERSION,\n"
        "            otlp_endpoint=settings.OTLP_ENDPOINT,\n"
        "        ))"
        if include_tracing else ""
    )
    tracing_middleware = (
        "\n                tracing=settings.ENABLE_TRACING,"
        if include_tracing else ""
    )
    tracing_middleware_class = (
        "\n                tracing_middleware_class=TracingMiddleware,"
        if include_tracing else ""
    )
    return dedent(f"""\
        from contextlib import asynccontextmanager

        from fastapi import FastAPI
        {tracing_import}
        from corewishlib.middlewares import MiddlewareStack
        from corewishlib.routing import register_routes, register_websockets

        from __PACKAGE_NAME__.infrastructure.bootstrap.container import ServiceContainer
        from __PACKAGE_NAME__.infrastructure.config.settings import settings
        from __PACKAGE_NAME__.infrastructure.logging.setup import cleanup_logging, configure_logging


        @asynccontextmanager
        async def lifespan(app: FastAPI):{tracing_lifespan}
            configure_logging(settings)
            container = ServiceContainer(settings)
            await container.startup()
            app.state.container = container
            yield
            await container.shutdown()
            cleanup_logging()


        def create_app() -> FastAPI:
            app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)
            MiddlewareStack.apply(
                app,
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
                cors_allow_credentials=True,
                auth=False,
                rate_limit=True,
                rate_limit_rpm=settings.RATE_LIMIT_RPM,
                compression=True,
                compression_min_size=512,
            )
            register_routes(app, "__PACKAGE_NAME__.api.routes", prefix=settings.API_PREFIX)
            register_websockets(app, "__PACKAGE_NAME__.api.websockets")
            return app
    """)


def _apply_feature_flags(
    templates: Dict[str, str],
    include_persistence: bool,
    include_auth: bool,
    include_docker: bool,
    include_redis: bool,
    include_rabbitmq: bool,
    include_minio: bool,
    include_vectordb: bool,
    include_consul: bool,
    include_opensearch: bool,
    include_tracing: bool = True,
) -> None:
    templates[".env.example"] = _render_env_example(
        include_persistence, include_auth, include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul, include_opensearch,
        include_tracing=include_tracing,
    )
    templates["pyproject.toml"] = _render_pyproject(
        include_persistence, include_auth, include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul, include_opensearch,
        include_tracing=include_tracing,
    )
    templates["README.md"] = _render_generator_readme(
        include_persistence, include_auth, include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul, include_opensearch
    )
    templates["src/__PACKAGE_NAME__/infrastructure/config/settings.py"] = _render_settings_template(
        include_persistence, include_auth, include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul, include_opensearch,
        include_tracing=include_tracing,
    )
    templates["src/__PACKAGE_NAME__/api/app.py"] = _render_app_py(include_tracing=include_tracing)
    templates["src/__PACKAGE_NAME__/api/routes/sample_items.py"] = _render_sample_items_route(include_auth)
    templates["src/__PACKAGE_NAME__/api/routes/system.py"] = _render_system_route(include_auth)
    if include_opensearch:
        templates["src/__PACKAGE_NAME__/infrastructure/logging/setup.py"] = dedent("""\
            from loguru import logger

            from corewishlib.logging import OpenSearchConfig, cleanup_opensearch_logging, setup_logging, setup_opensearch_logging


            def configure_logging(settings) -> None:
                setup_logging(service_name=settings.APP_NAME.lower().replace(" ", "-"), log_dir=settings.LOG_DIR, level=settings.LOG_LEVEL)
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
                cleanup_opensearch_logging()
        """)
    else:
        templates["src/__PACKAGE_NAME__/infrastructure/logging/setup.py"] = dedent("""\
            from loguru import logger

            from corewishlib.logging import setup_logging


            def configure_logging(settings) -> None:
                setup_logging(service_name=settings.APP_NAME.lower().replace(" ", "-"), log_dir=settings.LOG_DIR, level=settings.LOG_LEVEL)
                logger.info("Application logging configured")


            def cleanup_logging() -> None:
                return None
        """)

    if not include_auth:
        for path in [
            "src/__PACKAGE_NAME__/api/dependencies/auth.py",
            "src/__PACKAGE_NAME__/api/dependencies/authorization.py",
            "src/__PACKAGE_NAME__/api/routes/auth.py",
            "src/__PACKAGE_NAME__/application/dto/auth_dto.py",
            "src/__PACKAGE_NAME__/application/services/auth_service.py",
            "src/__PACKAGE_NAME__/domain/entities/user.py",
            "src/__PACKAGE_NAME__/domain/entities/refresh_token_session.py",
            "src/__PACKAGE_NAME__/domain/repositories/user_repository.py",
            "src/__PACKAGE_NAME__/domain/repositories/refresh_token_session_repository.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/user_model.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/refresh_token_session_model.py",
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_user_repository.py",
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_refresh_token_session_repository.py",
        ]:
            templates.pop(path, None)

    if not include_persistence:
        for path in [
            "scripts/manage_db.py",
            "alembic.ini",
            "alembic/script.py.mako",
            "alembic/env.py",
            "alembic/versions/README.md",
            "alembic/versions/0001_initial_schema.py",
            "src/__PACKAGE_NAME__/infrastructure/database/base.py",
            "src/__PACKAGE_NAME__/infrastructure/database/session.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/__init__.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/sample_item_model.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/user_model.py",
            "src/__PACKAGE_NAME__/infrastructure/database/models/refresh_token_session_model.py",
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_sample_item_repository.py",
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_user_repository.py",
            "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_refresh_token_session_repository.py",
            "src/__PACKAGE_NAME__/infrastructure/seeding/seeders.py",
        ]:
            templates.pop(path, None)
        templates["src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_sample_item_repository.py"] = _render_in_memory_sample_item_repository()
        if include_auth:
            templates["src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_user_repository.py"] = _render_in_memory_user_repository()
            templates["src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_refresh_token_session_repository.py"] = _render_in_memory_refresh_token_session_repository()
        templates["src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py"] = _render_container_no_persistence(
            include_auth, include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
        )
        if include_docker:
            templates["Dockerfile"] = _render_dockerfile(False)

    elif not include_auth:
        templates["src/__PACKAGE_NAME__/infrastructure/database/models/__init__.py"] = dedent("""\
            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel

            __all__ = ["SampleItemModel"]
        """)
        templates["alembic/env.py"] = _render_alembic_env_sample_only()
        templates["alembic/versions/0001_initial_schema.py"] = _render_sample_only_migration()
        templates["src/__PACKAGE_NAME__/infrastructure/seeding/seeders.py"] = _render_sample_only_seeders()
        templates["src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py"] = _render_container_persistence_no_auth(
            include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
        )
    else:
        templates["src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py"] = _render_container_full(
            include_redis, include_rabbitmq, include_minio, include_vectordb, include_consul
        )

    integration_files = {
        "src/__PACKAGE_NAME__/infrastructure/integrations/redis_client.py": include_redis,
        "src/__PACKAGE_NAME__/infrastructure/integrations/rabbitmq_client.py": include_rabbitmq,
        "src/__PACKAGE_NAME__/infrastructure/integrations/minio_client.py": include_minio,
        "src/__PACKAGE_NAME__/infrastructure/integrations/vectordb_client.py": include_vectordb,
        "src/__PACKAGE_NAME__/infrastructure/integrations/consul_client.py": include_consul,
    }
    for path, enabled in integration_files.items():
        if not enabled:
            templates.pop(path, None)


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
) -> Dict[str, str]:
    templates: Dict[str, str] = {}

    templates.update({
        ".gitignore": dedent("""\
            .venv/
            __pycache__/
            *.pyc
            .pytest_cache/
            .mypy_cache/
            .ruff_cache/
            .env
            dist/
            build/
            logs/
            downloads/
            *.db
            *.sqlite3
            alembic/versions/*.pyc
        """),
        ".env.example": dedent("""\
            APP_NAME=__SERVICE_NAME__
            APP_VERSION=0.1.0
            DEBUG=true
            HOST=0.0.0.0
            PORT=8000
            API_PREFIX=/api/v1
            LOG_LEVEL=INFO
            LOG_DIR=logs
            CORS_ORIGINS=*
            RATE_LIMIT_RPM=120

            DATABASE_URL=sqlite:///./__PACKAGE_NAME__.db

            AUTH_JWT_SECRET_KEY=change-this-in-development
            AUTH_JWT_ALGORITHM=HS256
            AUTH_ACCESS_TOKEN_EXPIRE_MINUTES=30
            AUTH_REFRESH_TOKEN_EXPIRE_DAYS=7
            AUTH_JWT_ISSUER=__PACKAGE_NAME__
            AUTH_JWT_AUDIENCE=__PACKAGE_NAME__-clients
            DEFAULT_ADMIN_EMAIL=admin@example.com
            DEFAULT_ADMIN_PASSWORD=ChangeMe123!
            REDIS_REFRESH_SESSION_PREFIX=refresh_session:

            ENABLE_OPENSEARCH=false
            OPENSEARCH_URL=https://localhost:9200
            OPENSEARCH_USERNAME=admin
            OPENSEARCH_PASSWORD=admin
            OPENSEARCH_INDEX_PREFIX=__PACKAGE_NAME__-logs
            OPENSEARCH_APPLICATION_NAME=__PACKAGE_NAME__
            OPENSEARCH_VERIFY_SSL=false

            ENABLE_REDIS=false
            REDIS_SENTINEL_CONNECTION=127.0.0.1:26379,serviceName=mymaster

            ENABLE_RABBITMQ=false
            RABBITMQ_HOST=localhost
            RABBITMQ_PORT=5672
            RABBITMQ_USERNAME=guest
            RABBITMQ_PASSWORD=guest
            RABBITMQ_VHOST=/

            ENABLE_MINIO=false
            MINIO_HOST=localhost
            MINIO_PORT=9000
            MINIO_ACCESS_KEY=minioadmin
            MINIO_SECRET_KEY=minioadmin
            MINIO_BUCKET_NAME=uploads
            MINIO_SECURE=false

            ENABLE_VECTOR_DB=false
            VECTOR_DB_BACKEND=milvus
            VECTOR_DB_COLLECTION_NAME=sample_items
            VECTOR_DB_DIMENSION=4
            MILVUS_HOST=localhost
            MILVUS_PORT=19530
            MILVUS_USER=
            MILVUS_PASSWORD=
            WEAVIATE_HTTP_HOST=localhost
            WEAVIATE_HTTP_PORT=8080
            WEAVIATE_HTTP_SECURE=false
            WEAVIATE_GRPC_HOST=localhost
            WEAVIATE_GRPC_PORT=50051
            WEAVIATE_GRPC_SECURE=false
            WEAVIATE_API_KEY=

            ENABLE_CONSUL=false
            CONSUL_HOST=localhost
            CONSUL_PORT=8500
            CONSUL_TOKEN=
        """),
        "README.md": dedent("""\
            # __SERVICE_NAME__

            This project was generated with `corewishlib-api` and is designed as a development-ready onion architecture backend.

            ## Layers

            - `domain`: entities and repository contracts
            - `application`: DTOs and use-case services
            - `infrastructure`: SQLAlchemy models, repositories, migrations, seeders, logging, and integrations
            - `api`: FastAPI app, routes, dependencies, and websocket registration

            ## Included

            - JWT auth with register, login, refresh, logout, and current-user endpoints
            - sample `User` and `SampleItem` entities
            - SQLAlchemy repositories
            - Alembic migration setup
            - database seeding command
            - `corewishlib` middleware stack
            - optional Redis, RabbitMQ, MinIO, vector DB, Consul, and OpenSearch bootstrap

            ## Quick Start

            ```bash
            python -m venv .venv
            .venv\\Scripts\\activate
            pip install -e .
            copy .env.example .env
            python scripts/manage_db.py upgrade
            python scripts/manage_db.py seed
            uvicorn main:app --reload
            ```
        """),
        "pyproject.toml": dedent("""\
            [build-system]
            requires = ["setuptools>=61.0", "wheel"]
            build-backend = "setuptools.build_meta"

            [project]
            name = "__PROJECT_NAME__"
            version = "0.1.0"
            description = "Generated FastAPI microservice template powered by corewishlib"
            readme = "README.md"
            requires-python = ">=3.10"
            dependencies = [
                "fastapi",
                "uvicorn[standard]",
                "pydantic>=2.0",
                "pydantic-settings>=2.0",
                "sqlalchemy>=2.0",
                "alembic>=1.13.0",
                "loguru",
                "email-validator",
                "corewishlib[all]>=1.0.1",
            ]

            [tool.setuptools.packages.find]
            where = ["src"]

            [tool.setuptools.package-dir]
            "" = "src"
        """),
        "main.py": dedent("""\
            from pathlib import Path
            import sys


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
        """),
        "alembic.ini": dedent("""\
            [alembic]
            script_location = alembic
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
        """),
        "alembic/script.py.mako": dedent("""\
            \"\"\"${message}

            Revision ID: ${up_revision}
            Revises: ${down_revision | comma,n}
            Create Date: ${create_date}
            \"\"\"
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
        """),
        "alembic/versions/README.md": "Place Alembic migration files in this directory.\n",
        "alembic/versions/0001_initial_schema.py": dedent("""\
            \"\"\"initial schema

            Revision ID: 0001_initial_schema
            Revises:
            Create Date: 2026-01-01 00:00:00
            \"\"\"
            from alembic import op
            import sqlalchemy as sa


            revision = "0001_initial_schema"
            down_revision = None
            branch_labels = None
            depends_on = None


            def upgrade() -> None:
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
                    "sample_items",
                    sa.Column("id", sa.String(length=36), nullable=False),
                    sa.Column("name", sa.String(length=120), nullable=False),
                    sa.Column("description", sa.String(length=500), nullable=False),
                    sa.Column("tags", sa.JSON(), nullable=False),
                    sa.Column("created_at", sa.DateTime(), nullable=False),
                    sa.PrimaryKeyConstraint("id"),
                )


            def downgrade() -> None:
                op.drop_table("sample_items")
                op.drop_index("ix_users_email", table_name="users")
                op.drop_table("users")
        """),
    })

    templates.update({
        "scripts/manage_db.py": dedent("""\
            from pathlib import Path
            import argparse
            import sys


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
                upgrade_parser = subparsers.add_parser("upgrade")
                upgrade_parser.add_argument("--revision", default="head")
                downgrade_parser = subparsers.add_parser("downgrade")
                downgrade_parser.add_argument("--revision", default="-1")
                revision_parser = subparsers.add_parser("revision")
                revision_parser.add_argument("message")
                seed_parser = subparsers.add_parser("seed")
                seed_parser.add_argument("--name", action="append", dest="names")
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
        """),
        "src/__PACKAGE_NAME__/__init__.py": "\"\"\"__SERVICE_NAME__ package.\"\"\"\n",
        "src/__PACKAGE_NAME__/api/__init__.py": "\"\"\"API layer.\"\"\"\n",
        "src/__PACKAGE_NAME__/application/__init__.py": "\"\"\"Application layer.\"\"\"\n",
        "src/__PACKAGE_NAME__/domain/__init__.py": "\"\"\"Domain layer.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/__init__.py": "\"\"\"Infrastructure layer.\"\"\"\n",
        "src/__PACKAGE_NAME__/api/routes/__init__.py": "\"\"\"HTTP route modules.\"\"\"\n",
        "src/__PACKAGE_NAME__/api/websockets/__init__.py": "\"\"\"Websocket registration modules.\"\"\"\n",
        "src/__PACKAGE_NAME__/api/dependencies/__init__.py": "\"\"\"API dependencies.\"\"\"\n",
        "src/__PACKAGE_NAME__/application/dto/__init__.py": "\"\"\"Application DTOs.\"\"\"\n",
        "src/__PACKAGE_NAME__/application/services/__init__.py": "\"\"\"Application services.\"\"\"\n",
        "src/__PACKAGE_NAME__/domain/entities/__init__.py": "\"\"\"Domain entities.\"\"\"\n",
        "src/__PACKAGE_NAME__/domain/repositories/__init__.py": "\"\"\"Repository contracts.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/bootstrap/__init__.py": "\"\"\"Bootstrap code.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/config/__init__.py": "\"\"\"Configuration helpers.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/database/__init__.py": "\"\"\"Database infrastructure.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/logging/__init__.py": "\"\"\"Logging setup.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/repositories/__init__.py": "\"\"\"Repository implementations.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/seeding/__init__.py": "\"\"\"Database seeders.\"\"\"\n",
        "src/__PACKAGE_NAME__/infrastructure/integrations/__init__.py": "\"\"\"External service integrations.\"\"\"\n",
    })

    templates.update({
        "src/__PACKAGE_NAME__/api/app.py": dedent("""\
            from contextlib import asynccontextmanager

            from fastapi import FastAPI

            from corewishlib.middlewares import MiddlewareStack
            from corewishlib.routing import register_routes, register_websockets

            from __PACKAGE_NAME__.infrastructure.bootstrap.container import ServiceContainer
            from __PACKAGE_NAME__.infrastructure.config.settings import settings
            from __PACKAGE_NAME__.infrastructure.logging.setup import cleanup_logging, configure_logging


            @asynccontextmanager
            async def lifespan(app: FastAPI):
                configure_logging(settings)
                container = ServiceContainer(settings)
                await container.startup()
                app.state.container = container
                yield
                await container.shutdown()
                cleanup_logging()


            def create_app() -> FastAPI:
                app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)
                MiddlewareStack.apply(
                    app,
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
                    cors_allow_credentials=True,
                    auth=False,
                    rate_limit=True,
                    rate_limit_rpm=settings.RATE_LIMIT_RPM,
                    compression=True,
                    compression_min_size=512,
                )
                register_routes(app, "__PACKAGE_NAME__.api.routes", prefix=settings.API_PREFIX)
                register_websockets(app, "__PACKAGE_NAME__.api.websockets")
                return app
        """),
        "src/__PACKAGE_NAME__/api/dependencies/auth.py": dedent("""\
            from fastapi import Depends, HTTPException, Request, status
            from fastapi.security import OAuth2PasswordBearer


            oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


            async def get_current_user(request: Request, token: str = Depends(oauth2_scheme)):
                user = await request.app.state.container.auth_service.get_current_user(token)
                if user is None:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid or expired access token",
                    )
                return user
        """),
        "src/__PACKAGE_NAME__/api/routes/auth.py": dedent("""\
            from fastapi import APIRouter, Depends, HTTPException, Request, status

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.auth import get_current_user, oauth2_scheme
            from __PACKAGE_NAME__.application.dto.auth_dto import LoginRequestDTO, RefreshTokenDTO, RegisterUserDTO


            router = APIRouter(prefix="/auth", tags=["auth"])


            @router.post("/register")
            async def register_user(payload: RegisterUserDTO, request: Request):
                try:
                    user = await request.app.state.container.auth_service.register_user(payload)
                except ValueError as exc:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
                return success_response(message="User registered successfully", data=user.model_dump())


            @router.post("/login")
            async def login(payload: LoginRequestDTO, request: Request):
                result = await request.app.state.container.auth_service.login(payload)
                if result is None:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
                return success_response(message="Login successful", data=result.model_dump())


            @router.post("/refresh")
            async def refresh(payload: RefreshTokenDTO, request: Request):
                result = await request.app.state.container.auth_service.refresh_tokens(payload.refresh_token)
                if result is None:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
                return success_response(message="Token refreshed successfully", data=result.model_dump())


            @router.post("/logout")
            async def logout(request: Request, token: str = Depends(oauth2_scheme)):
                await request.app.state.container.auth_service.logout(token)
                return success_response(message="Logout successful", data={"logged_out": True})


            @router.get("/me")
            async def me(current_user=Depends(get_current_user)):
                return success_response(message="Current user retrieved successfully", data=current_user.model_dump())
        """),
        "src/__PACKAGE_NAME__/api/routes/sample_items.py": dedent("""\
            from fastapi import APIRouter, HTTPException, Request

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.authorization import authorize_route
            from __PACKAGE_NAME__.application.dto.sample_item_dto import CreateSampleItemDTO


            router = APIRouter(prefix="/sample-items", tags=["sample-items"])


            @router.get("", dependencies=[authorized()])
            async def list_sample_items(request: Request):
                items = await request.app.state.container.sample_item_service.list_items()
                return success_response(
                    message="Sample items retrieved successfully",
                    data={"items": [item.model_dump() for item in items]},
                )


            @router.get("/{item_id}", dependencies=[authorized()])
            async def get_sample_item(item_id: str, request: Request):
                item = await request.app.state.container.sample_item_service.get_item(item_id)
                if item is None:
                    raise HTTPException(status_code=404, detail="Sample item not found")
                return success_response(message="Sample item retrieved successfully", data=item.model_dump())


            @router.post("", dependencies=[authorized("admin", "editor")])
            async def create_sample_item(payload: CreateSampleItemDTO, request: Request):
                item = await request.app.state.container.sample_item_service.create_item(payload)
                return success_response(message="Sample item created successfully", data=item.model_dump())
        """),
        "src/__PACKAGE_NAME__/api/routes/system.py": dedent("""\
            from fastapi import APIRouter, Request

            from corewishlib.responses import success_response


            router = APIRouter(prefix="/system", tags=["system"])


            @router.get("/info")
            async def get_system_info(request: Request):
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
        """),
        "src/__PACKAGE_NAME__/api/websockets/notifications.py": dedent("""\
            from fastapi import FastAPI, WebSocket


            def register(app: FastAPI):
                @app.websocket("/ws/notifications")
                async def notifications_socket(websocket: WebSocket):
                    await websocket.accept()
                    await websocket.send_json({"message": "Websocket connected", "service": "__SERVICE_NAME__"})
                    await websocket.close()
        """),
    })

    templates.update({
        "src/__PACKAGE_NAME__/application/dto/auth_dto.py": dedent("""\
            from datetime import datetime

            from pydantic import BaseModel, EmailStr, Field


            class RegisterUserDTO(BaseModel):
                email: EmailStr
                password: str = Field(..., min_length=8)
                full_name: str = Field(..., min_length=1, max_length=120)


            class LoginRequestDTO(BaseModel):
                email: EmailStr
                password: str


            class RefreshTokenDTO(BaseModel):
                refresh_token: str


            class AuthUserDTO(BaseModel):
                id: str
                email: EmailStr
                full_name: str
                roles: list[str]
                is_active: bool
                created_at: datetime
                last_login_at: datetime | None = None


            class AuthTokenResponseDTO(BaseModel):
                access_token: str
                refresh_token: str
                token_type: str
                expires_in: int
                refresh_expires_in: int
                user: AuthUserDTO
        """),
        "src/__PACKAGE_NAME__/application/dto/sample_item_dto.py": dedent("""\
            from datetime import datetime

            from pydantic import BaseModel, Field


            class CreateSampleItemDTO(BaseModel):
                name: str = Field(..., min_length=1, max_length=120)
                description: str = Field(default="", max_length=500)
                tags: list[str] = Field(default_factory=list)


            class SampleItemDTO(BaseModel):
                id: str
                name: str
                description: str
                tags: list[str]
                created_at: datetime
        """),
        "src/__PACKAGE_NAME__/domain/entities/user.py": dedent("""\
            from dataclasses import dataclass, field
            from datetime import datetime


            @dataclass(slots=True)
            class User:
                id: str
                email: str
                full_name: str
                password_hash: str
                roles: list[str] = field(default_factory=lambda: ["user"])
                is_active: bool = True
                created_at: datetime = field(default_factory=datetime.utcnow)
                last_login_at: datetime | None = None
        """),
        "src/__PACKAGE_NAME__/domain/entities/sample_item.py": dedent("""\
            from dataclasses import dataclass, field
            from datetime import datetime


            @dataclass(slots=True)
            class SampleItem:
                id: str
                name: str
                description: str
                tags: list[str] = field(default_factory=list)
                created_at: datetime = field(default_factory=datetime.utcnow)
        """),
        "src/__PACKAGE_NAME__/domain/repositories/user_repository.py": dedent("""\
            from abc import ABC, abstractmethod

            from __PACKAGE_NAME__.domain.entities.user import User


            class UserRepository(ABC):
                @abstractmethod
                async def add(self, user: User) -> User:
                    raise NotImplementedError

                @abstractmethod
                async def update(self, user: User) -> User:
                    raise NotImplementedError

                @abstractmethod
                async def get_by_id(self, user_id: str) -> User | None:
                    raise NotImplementedError

                @abstractmethod
                async def get_by_email(self, email: str) -> User | None:
                    raise NotImplementedError
        """),
        "src/__PACKAGE_NAME__/domain/repositories/sample_item_repository.py": dedent("""\
            from abc import ABC, abstractmethod

            from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem


            class SampleItemRepository(ABC):
                @abstractmethod
                async def add(self, item: SampleItem) -> SampleItem:
                    raise NotImplementedError

                @abstractmethod
                async def get_by_id(self, item_id: str) -> SampleItem | None:
                    raise NotImplementedError

                @abstractmethod
                async def list_all(self) -> list[SampleItem]:
                    raise NotImplementedError
        """),
        "src/__PACKAGE_NAME__/application/services/auth_service.py": dedent("""\
            from datetime import datetime
            from uuid import uuid4

            from corewishlib.auth import JWTManager, PasswordHasher

            from __PACKAGE_NAME__.application.dto.auth_dto import (
                AuthTokenResponseDTO,
                AuthUserDTO,
                LoginRequestDTO,
                RegisterUserDTO,
            )
            from __PACKAGE_NAME__.domain.entities.user import User
            from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


            class AuthService:
                def __init__(self, user_repository: UserRepository, jwt_manager: JWTManager, password_hasher: PasswordHasher, token_blocklist):
                    self.user_repository = user_repository
                    self.jwt_manager = jwt_manager
                    self.password_hasher = password_hasher
                    self.token_blocklist = token_blocklist

                async def register_user(self, payload: RegisterUserDTO) -> AuthUserDTO:
                    existing = await self.user_repository.get_by_email(payload.email)
                    if existing is not None:
                        raise ValueError("A user with this email already exists")
                    user = User(
                        id=str(uuid4()),
                        email=str(payload.email).lower(),
                        full_name=payload.full_name,
                        password_hash=self.password_hasher.hash_password(payload.password),
                        roles=["user"],
                        is_active=True,
                    )
                    return self._to_user_dto(await self.user_repository.add(user))

                async def login(self, payload: LoginRequestDTO) -> AuthTokenResponseDTO | None:
                    user = await self.user_repository.get_by_email(payload.email)
                    if user is None or not user.is_active:
                        return None
                    if not self.password_hasher.verify_password(payload.password, user.password_hash):
                        return None
                    user.last_login_at = datetime.utcnow()
                    user = await self.user_repository.update(user)
                    token_pair = self.jwt_manager.create_token_pair(subject=user.id, username=user.email, roles=user.roles)
                    return AuthTokenResponseDTO(
                        access_token=token_pair.access_token,
                        refresh_token=token_pair.refresh_token,
                        token_type=token_pair.token_type,
                        expires_in=token_pair.expires_in,
                        refresh_expires_in=token_pair.refresh_expires_in,
                        user=self._to_user_dto(user),
                    )

                async def refresh_tokens(self, refresh_token: str) -> AuthTokenResponseDTO | None:
                    try:
                        payload = self.jwt_manager.verify_token(refresh_token, expected_type="refresh")
                    except Exception:
                        return None
                    user = await self.user_repository.get_by_id(payload["sub"])
                    if user is None or not user.is_active:
                        return None
                    token_pair = self.jwt_manager.create_token_pair(subject=user.id, username=user.email, roles=user.roles)
                    return AuthTokenResponseDTO(
                        access_token=token_pair.access_token,
                        refresh_token=token_pair.refresh_token,
                        token_type=token_pair.token_type,
                        expires_in=token_pair.expires_in,
                        refresh_expires_in=token_pair.refresh_expires_in,
                        user=self._to_user_dto(user),
                    )

                async def get_current_user(self, access_token: str) -> AuthUserDTO | None:
                    try:
                        payload = self.jwt_manager.verify_token(access_token, expected_type="access")
                    except Exception:
                        return None
                    if self.token_blocklist.contains(payload.get("jti", "")):
                        return None
                    user = await self.user_repository.get_by_id(payload["sub"])
                    if user is None or not user.is_active:
                        return None
                    return self._to_user_dto(user)

                async def logout(self, access_token: str) -> None:
                    payload = self.jwt_manager.try_decode(access_token)
                    if payload and payload.get("jti"):
                        self.token_blocklist.add(payload["jti"])

                def _to_user_dto(self, user: User) -> AuthUserDTO:
                    return AuthUserDTO(
                        id=user.id,
                        email=user.email,
                        full_name=user.full_name,
                        roles=user.roles,
                        is_active=user.is_active,
                        created_at=user.created_at,
                        last_login_at=user.last_login_at,
                    )
        """),
        "src/__PACKAGE_NAME__/application/services/sample_item_service.py": dedent("""\
            from uuid import uuid4

            from corewishlib.utils import utc_now

            from __PACKAGE_NAME__.application.dto.sample_item_dto import CreateSampleItemDTO, SampleItemDTO
            from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem
            from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository


            class SampleItemService:
                def __init__(self, repository: SampleItemRepository):
                    self.repository = repository

                async def create_item(self, payload: CreateSampleItemDTO) -> SampleItemDTO:
                    entity = SampleItem(
                        id=str(uuid4()),
                        name=payload.name,
                        description=payload.description,
                        tags=payload.tags,
                        created_at=utc_now(),
                    )
                    return self._to_dto(await self.repository.add(entity))

                async def get_item(self, item_id: str) -> SampleItemDTO | None:
                    entity = await self.repository.get_by_id(item_id)
                    return self._to_dto(entity) if entity else None

                async def list_items(self) -> list[SampleItemDTO]:
                    return [self._to_dto(entity) for entity in await self.repository.list_all()]

                def _to_dto(self, entity: SampleItem) -> SampleItemDTO:
                    return SampleItemDTO(
                        id=entity.id,
                        name=entity.name,
                        description=entity.description,
                        tags=entity.tags,
                        created_at=entity.created_at,
                    )
        """),
    })

    templates.update({
        "src/__PACKAGE_NAME__/infrastructure/config/settings.py": dedent("""\
            from pydantic_settings import BaseSettings, SettingsConfigDict


            class Settings(BaseSettings):
                model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

                APP_NAME: str = "__SERVICE_NAME__"
                APP_VERSION: str = "0.1.0"
                DEBUG: bool = True
                HOST: str = "0.0.0.0"
                PORT: int = 8000
                API_PREFIX: str = "/api/v1"
                LOG_LEVEL: str = "INFO"
                LOG_DIR: str = "logs"
                CORS_ORIGINS: str = "*"
                RATE_LIMIT_RPM: int = 120
                DATABASE_URL: str = "sqlite:///./__PACKAGE_NAME__.db"
                AUTH_JWT_SECRET_KEY: str = "change-this-in-development"
                AUTH_JWT_ALGORITHM: str = "HS256"
                AUTH_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
                AUTH_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
                AUTH_JWT_ISSUER: str = "__PACKAGE_NAME__"
                AUTH_JWT_AUDIENCE: str = "__PACKAGE_NAME__-clients"
                DEFAULT_ADMIN_EMAIL: str = "admin@example.com"
                DEFAULT_ADMIN_PASSWORD: str = "ChangeMe123!"
                REDIS_REFRESH_SESSION_PREFIX: str = "refresh_session:"
                ENABLE_OPENSEARCH: bool = False
                OPENSEARCH_URL: str = "https://localhost:9200"
                OPENSEARCH_USERNAME: str = "admin"
                OPENSEARCH_PASSWORD: str = "admin"
                OPENSEARCH_INDEX_PREFIX: str = "__PACKAGE_NAME__-logs"
                OPENSEARCH_APPLICATION_NAME: str = "__PACKAGE_NAME__"
                OPENSEARCH_VERIFY_SSL: bool = False
                ENABLE_REDIS: bool = False
                REDIS_SENTINEL_CONNECTION: str = ""
                ENABLE_RABBITMQ: bool = False
                RABBITMQ_HOST: str = "localhost"
                RABBITMQ_PORT: int = 5672
                RABBITMQ_USERNAME: str = "guest"
                RABBITMQ_PASSWORD: str = "guest"
                RABBITMQ_VHOST: str = "/"
                ENABLE_MINIO: bool = False
                MINIO_HOST: str = "localhost"
                MINIO_PORT: int = 9000
                MINIO_ACCESS_KEY: str = "minioadmin"
                MINIO_SECRET_KEY: str = "minioadmin"
                MINIO_BUCKET_NAME: str = "uploads"
                MINIO_SECURE: bool = False
                ENABLE_VECTOR_DB: bool = False
                VECTOR_DB_BACKEND: str = "milvus"
                VECTOR_DB_COLLECTION_NAME: str = "sample_items"
                VECTOR_DB_DIMENSION: int = 4
                MILVUS_HOST: str = "localhost"
                MILVUS_PORT: int = 19530
                MILVUS_USER: str = ""
                MILVUS_PASSWORD: str = ""
                WEAVIATE_HTTP_HOST: str = "localhost"
                WEAVIATE_HTTP_PORT: int = 8080
                WEAVIATE_HTTP_SECURE: bool = False
                WEAVIATE_GRPC_HOST: str = "localhost"
                WEAVIATE_GRPC_PORT: int = 50051
                WEAVIATE_GRPC_SECURE: bool = False
                WEAVIATE_API_KEY: str = ""
                ENABLE_CONSUL: bool = False
                CONSUL_HOST: str = "localhost"
                CONSUL_PORT: int = 8500
                CONSUL_TOKEN: str = ""

                @property
                def cors_origins(self) -> list[str]:
                    if self.CORS_ORIGINS.strip() == "*":
                        return ["*"]
                    return [item.strip() for item in self.CORS_ORIGINS.split(",") if item.strip()]


            settings = Settings()
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/base.py": "from sqlalchemy.orm import declarative_base\n\n\nBase = declarative_base()\n",
        "src/__PACKAGE_NAME__/infrastructure/database/session.py": dedent("""\
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker

            from __PACKAGE_NAME__.infrastructure.config.settings import settings


            engine_kwargs = {"future": True}
            if settings.DATABASE_URL.startswith("sqlite"):
                engine_kwargs["connect_args"] = {"check_same_thread": False}

            engine = create_engine(settings.DATABASE_URL, **engine_kwargs)
            SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/models/__init__.py": dedent("""\
            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel

            __all__ = ["SampleItemModel", "UserModel"]
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/models/user_model.py": dedent("""\
            from sqlalchemy import Boolean, Column, DateTime, JSON, String

            from __PACKAGE_NAME__.infrastructure.database.base import Base


            class UserModel(Base):
                __tablename__ = "users"

                id = Column(String(36), primary_key=True)
                email = Column(String(255), nullable=False, unique=True, index=True)
                full_name = Column(String(120), nullable=False)
                password_hash = Column(String(512), nullable=False)
                roles = Column(JSON, nullable=False, default=list)
                is_active = Column(Boolean, nullable=False, default=True)
                created_at = Column(DateTime, nullable=False)
                last_login_at = Column(DateTime, nullable=True)
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/models/sample_item_model.py": dedent("""\
            from sqlalchemy import Column, DateTime, JSON, String

            from __PACKAGE_NAME__.infrastructure.database.base import Base


            class SampleItemModel(Base):
                __tablename__ = "sample_items"

                id = Column(String(36), primary_key=True)
                name = Column(String(120), nullable=False)
                description = Column(String(500), nullable=False, default="")
                tags = Column(JSON, nullable=False, default=list)
                created_at = Column(DateTime, nullable=False)
        """),
        "src/__PACKAGE_NAME__/infrastructure/logging/setup.py": dedent("""\
            from loguru import logger

            from corewishlib.logging import OpenSearchConfig, cleanup_opensearch_logging, setup_logging, setup_opensearch_logging


            def configure_logging(settings) -> None:
                setup_logging(service_name=settings.APP_NAME.lower().replace(" ", "-"), log_dir=settings.LOG_DIR, level=settings.LOG_LEVEL)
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
                cleanup_opensearch_logging()
        """),
        "src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_token_blocklist.py": dedent("""\
            class InMemoryTokenBlocklist:
                def __init__(self):
                    self._revoked = set()

                def add(self, token_id: str) -> None:
                    self._revoked.add(token_id)

                def contains(self, token_id: str) -> bool:
                    return token_id in self._revoked
        """),
        "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_user_repository.py": dedent("""\
            from __PACKAGE_NAME__.domain.entities.user import User
            from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel


            class SQLAlchemyUserRepository(UserRepository):
                def __init__(self, session_factory):
                    self.session_factory = session_factory

                async def add(self, user: User) -> User:
                    with self.session_factory() as session:
                        model = UserModel(
                            id=user.id,
                            email=user.email,
                            full_name=user.full_name,
                            password_hash=user.password_hash,
                            roles=user.roles,
                            is_active=user.is_active,
                            created_at=user.created_at,
                            last_login_at=user.last_login_at,
                        )
                        session.add(model)
                        session.commit()
                        return self._to_domain(model)

                async def update(self, user: User) -> User:
                    with self.session_factory() as session:
                        model = session.query(UserModel).filter_by(id=user.id).first()
                        model.email = user.email
                        model.full_name = user.full_name
                        model.password_hash = user.password_hash
                        model.roles = user.roles
                        model.is_active = user.is_active
                        model.last_login_at = user.last_login_at
                        session.commit()
                        return self._to_domain(model)

                async def get_by_id(self, user_id: str) -> User | None:
                    with self.session_factory() as session:
                        model = session.query(UserModel).filter_by(id=user_id).first()
                        return self._to_domain(model) if model else None

                async def get_by_email(self, email: str) -> User | None:
                    with self.session_factory() as session:
                        model = session.query(UserModel).filter_by(email=str(email).lower()).first()
                        return self._to_domain(model) if model else None

                def _to_domain(self, model: UserModel) -> User:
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
        """),
        "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_sample_item_repository.py": dedent("""\
            from __PACKAGE_NAME__.domain.entities.sample_item import SampleItem
            from __PACKAGE_NAME__.domain.repositories.sample_item_repository import SampleItemRepository
            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel


            class SQLAlchemySampleItemRepository(SampleItemRepository):
                def __init__(self, session_factory):
                    self.session_factory = session_factory

                async def add(self, item: SampleItem) -> SampleItem:
                    with self.session_factory() as session:
                        model = SampleItemModel(
                            id=item.id,
                            name=item.name,
                            description=item.description,
                            tags=item.tags,
                            created_at=item.created_at,
                        )
                        session.add(model)
                        session.commit()
                        return self._to_domain(model)

                async def get_by_id(self, item_id: str) -> SampleItem | None:
                    with self.session_factory() as session:
                        model = session.query(SampleItemModel).filter_by(id=item_id).first()
                        return self._to_domain(model) if model else None

                async def list_all(self) -> list[SampleItem]:
                    with self.session_factory() as session:
                        models = session.query(SampleItemModel).order_by(SampleItemModel.created_at.desc()).all()
                        return [self._to_domain(model) for model in models]

                def _to_domain(self, model: SampleItemModel) -> SampleItem:
                    return SampleItem(
                        id=model.id,
                        name=model.name,
                        description=model.description,
                        tags=list(model.tags or []),
                        created_at=model.created_at,
                    )
        """),
    })

    templates.update({
        "alembic/env.py": dedent("""\
            from __future__ import with_statement

            from logging.config import fileConfig

            from alembic import context
            from sqlalchemy import engine_from_config, pool

            from __PACKAGE_NAME__.infrastructure.config.settings import settings
            from __PACKAGE_NAME__.infrastructure.database.base import Base
            from __PACKAGE_NAME__.infrastructure.database.models import sample_item_model, user_model


            config = context.config
            config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

            if config.config_file_name is not None:
                fileConfig(config.config_file_name)

            target_metadata = Base.metadata


            def run_migrations_offline() -> None:
                context.configure(
                    url=config.get_main_option("sqlalchemy.url"),
                    target_metadata=target_metadata,
                    literal_binds=True,
                    compare_type=True,
                )
                with context.begin_transaction():
                    context.run_migrations()


            def run_migrations_online() -> None:
                connectable = engine_from_config(
                    config.get_section(config.config_ini_section, {}),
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
        """),
        "src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py": dedent("""\
            from corewishlib.auth import JWTManager, PasswordHasher
            from corewishlib.process import HealthTracker

            from __PACKAGE_NAME__.application.services.auth_service import AuthService
            from __PACKAGE_NAME__.application.services.sample_item_service import SampleItemService
            from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal
            from __PACKAGE_NAME__.infrastructure.integrations.consul_client import create_consul_service
            from __PACKAGE_NAME__.infrastructure.integrations.minio_client import create_minio_service
            from __PACKAGE_NAME__.infrastructure.integrations.rabbitmq_client import create_rabbitmq_publisher
            from __PACKAGE_NAME__.infrastructure.integrations.redis_client import create_redis_client
            from __PACKAGE_NAME__.infrastructure.integrations.vectordb_client import create_vector_db_service
            from __PACKAGE_NAME__.infrastructure.repositories.in_memory_token_blocklist import InMemoryTokenBlocklist
            from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_sample_item_repository import SQLAlchemySampleItemRepository
            from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository


            class ServiceContainer:
                def __init__(self, settings):
                    self.settings = settings
                    self.health_tracker = HealthTracker()
                    self.jwt_manager = JWTManager(
                        secret_key=settings.AUTH_JWT_SECRET_KEY,
                        algorithm=settings.AUTH_JWT_ALGORITHM,
                        issuer=settings.AUTH_JWT_ISSUER,
                        audience=settings.AUTH_JWT_AUDIENCE,
                        access_token_expire_minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,
                        refresh_token_expire_days=settings.AUTH_REFRESH_TOKEN_EXPIRE_DAYS,
                    )
                    self.password_hasher = PasswordHasher()
                    self.token_blocklist = InMemoryTokenBlocklist()
                    self.user_repository = SQLAlchemyUserRepository(SessionLocal)
                    self.sample_item_repository = SQLAlchemySampleItemRepository(SessionLocal)
                    self.auth_service = AuthService(
                        user_repository=self.user_repository,
                        jwt_manager=self.jwt_manager,
                        password_hasher=self.password_hasher,
                        token_blocklist=self.token_blocklist,
                    )
                    self.sample_item_service = SampleItemService(self.sample_item_repository)
                    self.redis_client = None
                    self.rabbitmq_publisher = None
                    self.minio_service = None
                    self.vector_db_service = None
                    self.consul_service = None

                async def startup(self):
                    self.redis_client = await self._track_async("redis", self.settings.ENABLE_REDIS, create_redis_client(self.settings))
                    self.minio_service = await self._track_async("minio", self.settings.ENABLE_MINIO, create_minio_service(self.settings))
                    self.vector_db_service = await self._track_async("vector_db", self.settings.ENABLE_VECTOR_DB, create_vector_db_service(self.settings))
                    self.consul_service = await self._track_async("consul", self.settings.ENABLE_CONSUL, create_consul_service(self.settings))
                    self.rabbitmq_publisher = await self._track_async("rabbitmq", self.settings.ENABLE_RABBITMQ, create_rabbitmq_publisher(self.settings))

                async def shutdown(self):
                    if self.vector_db_service is not None:
                        await self.vector_db_service.close()
                    if self.rabbitmq_publisher is not None:
                        self.rabbitmq_publisher.close()
                    if self.minio_service is not None:
                        self.minio_service.close()

                async def _track_async(self, component: str, enabled: bool, awaitable):
                    if not enabled:
                        return None
                    self.health_tracker.set_initializing(component)
                    try:
                        result = await awaitable
                        if result is None:
                            self.health_tracker.set_unhealthy(component, "enabled but not configured")
                        else:
                            self.health_tracker.set_healthy(component)
                        return result
                    except Exception as exc:
                        self.health_tracker.set_unhealthy(component, str(exc))
                        return None

                def integration_summary(self) -> dict:
                    return {
                        "database": True,
                        "redis": self.redis_client is not None,
                        "rabbitmq": self.rabbitmq_publisher is not None,
                        "minio": self.minio_service is not None,
                        "vector_db": self.vector_db_service is not None,
                        "consul": self.consul_service is not None,
                    }
        """),
        "src/__PACKAGE_NAME__/infrastructure/seeding/seeders.py": dedent("""\
            from datetime import datetime
            from uuid import uuid4

            from corewishlib.auth import PasswordHasher

            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel


            def register_seeders(registry) -> None:
                registry.register("users", seed_users)
                registry.register("sample_items", seed_sample_items)


            def seed_users(session, settings) -> None:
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
                        created_at=datetime.utcnow(),
                        last_login_at=None,
                    )
                )


            def seed_sample_items(session, settings) -> None:
                if session.query(SampleItemModel).count() > 0:
                    return
                session.add_all([
                    SampleItemModel(
                        id=str(uuid4()),
                        name="Starter Item",
                        description="Seeded sample item for local development",
                        tags=["seed", "demo"],
                        created_at=datetime.utcnow(),
                    ),
                    SampleItemModel(
                        id=str(uuid4()),
                        name="Second Item",
                        description="Another seeded item",
                        tags=["seed"],
                        created_at=datetime.utcnow(),
                    ),
                ])
        """),
        "src/__PACKAGE_NAME__/infrastructure/integrations/redis_client.py": dedent("""\
            from corewishlib.messaging.redis import get_redis_sentinel_client, parse_sentinel_connection_string


            async def create_redis_client(settings):
                if not settings.ENABLE_REDIS or not settings.REDIS_SENTINEL_CONNECTION:
                    return None
                config = parse_sentinel_connection_string(settings.REDIS_SENTINEL_CONNECTION)
                _, redis_client = await get_redis_sentinel_client(config)
                return redis_client
        """),
        "src/__PACKAGE_NAME__/infrastructure/integrations/rabbitmq_client.py": dedent("""\
            from corewishlib.messaging.rabbitmq import RabbitMQPublisher, RabbitMQSettings


            async def create_rabbitmq_publisher(settings):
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
        """),
        "src/__PACKAGE_NAME__/infrastructure/integrations/minio_client.py": dedent("""\
            from corewishlib.storage import MinioConfig, MinioService


            async def create_minio_service(settings):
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
        """),
        "src/__PACKAGE_NAME__/infrastructure/integrations/vectordb_client.py": dedent("""\
            from corewishlib.storage import MilvusVectorDBConfig, VectorDBService, WeaviateVectorDBConfig


            async def create_vector_db_service(settings):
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
        """),
        "src/__PACKAGE_NAME__/infrastructure/integrations/consul_client.py": dedent("""\
            from corewishlib.discovery import ConsulService


            async def create_consul_service(settings):
                if not settings.ENABLE_CONSUL:
                    return None
                return ConsulService(host=settings.CONSUL_HOST, port=settings.CONSUL_PORT, token=settings.CONSUL_TOKEN or None)
        """),
    })

    templates.update({
        "README.md": dedent("""\
            # __SERVICE_NAME__

            This project was generated with `corewishlib-api` and is designed as a development-ready onion architecture backend.

            ## Layers

            - `domain`: entities and repository contracts
            - `application`: DTOs and use-case services
            - `infrastructure`: SQLAlchemy models, repositories, migrations, seeders, logging, and integrations
            - `api`: FastAPI app, routes, dependencies, and websocket registration

            ## Included

            - JWT auth with register, login, refresh, logout, and current-user endpoints
            - persisted refresh sessions in the database, with optional Redis cache
            - role-based authorization helpers with `authorized(...)` and `authorize_route(...)`
            - sample `User` and `SampleItem` entities
            - SQLAlchemy repositories
            - Alembic migration setup with an initial migration
            - database seeding command
            - `corewishlib` middleware stack
            - optional Redis, RabbitMQ, MinIO, vector DB, Consul, and OpenSearch bootstrap

            ## Quick Start

            ```bash
            python -m venv .venv
            .venv\\Scripts\\activate
            pip install -e .
            copy .env.example .env
            python scripts/manage_db.py upgrade
            python scripts/manage_db.py seed
            uvicorn main:app --reload
            ```

            ## Auth Flow

            - `POST /api/v1/auth/register`
            - `POST /api/v1/auth/login`
            - `POST /api/v1/auth/refresh`
            - `POST /api/v1/auth/logout`
            - `GET /api/v1/auth/me`

            Refresh tokens are stored persistently. Logging out revokes the refresh session. Access tokens remain valid until they expire, which keeps the API stateless for normal request authentication.

            ## Authorization

            The template provides an `authorized(...)` dependency helper that feels similar to a .NET `[Authorize]` attribute:

            ```python
            from fastapi import APIRouter

            from __PACKAGE_NAME__.api.dependencies.authorization import authorized


            router = APIRouter()


            @router.get("/admin", dependencies=[authorized("admin")])
            async def admin_only():
                return {"ok": True}
            ```

            You can also use `authorized()` with no roles when you only need authentication.

            If you prefer to keep authorization attached to the route decorator itself, the template also includes `authorize_route(...)`:

            ```python
            from fastapi import APIRouter

            from __PACKAGE_NAME__.api.dependencies.authorization import authorize_route


            router = APIRouter()


            @authorize_route(router.get, "/reports", roles=("admin",))
            async def reports():
                return {"ok": True}
            ```

            ## Database Commands

            ```bash
            python scripts/manage_db.py upgrade
            python scripts/manage_db.py revision "add_orders_table"
            python scripts/manage_db.py seed
            ```

            ## Optional Local Tooling

            If the project was generated with `--docker`, you will also get `Dockerfile`, `.dockerignore`, and `docker-compose.yml`.

            If the project was generated with `--devcontainer`, you will also get a `.devcontainer/` setup for VS Code.
        """),
        "alembic/versions/0001_initial_schema.py": dedent("""\
            \"\"\"initial schema

            Revision ID: 0001_initial_schema
            Revises:
            Create Date: 2026-01-01 00:00:00
            \"\"\"
            from alembic import op
            import sqlalchemy as sa


            revision = "0001_initial_schema"
            down_revision = None
            branch_labels = None
            depends_on = None


            def upgrade() -> None:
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

                op.create_table(
                    "sample_items",
                    sa.Column("id", sa.String(length=36), nullable=False),
                    sa.Column("name", sa.String(length=120), nullable=False),
                    sa.Column("description", sa.String(length=500), nullable=False),
                    sa.Column("tags", sa.JSON(), nullable=False),
                    sa.Column("created_at", sa.DateTime(), nullable=False),
                    sa.PrimaryKeyConstraint("id"),
                )


            def downgrade() -> None:
                op.drop_table("sample_items")
                op.drop_index("ix_refresh_token_sessions_user_id", table_name="refresh_token_sessions")
                op.drop_table("refresh_token_sessions")
                op.drop_index("ix_users_email", table_name="users")
                op.drop_table("users")
        """),
        "src/__PACKAGE_NAME__/api/dependencies/authorization.py": dedent("""\
            from corewishlib.auth import authorize, authorized_route as _authorized_route

            from __PACKAGE_NAME__.api.dependencies.auth import get_current_user


            def authorized(*roles: str):
                role_list = [role for role in roles if role]
                return authorize(get_current_user, roles=role_list or None)


            def authorize_route(route_factory, *route_args, roles: tuple[str, ...] = (), **route_kwargs):
                role_list = [role for role in roles if role]
                return _authorized_route(
                    route_factory,
                    *route_args,
                    current_user_dependency=get_current_user,
                    roles=role_list or None,
                    **route_kwargs,
                )
        """),
        "src/__PACKAGE_NAME__/api/routes/auth.py": dedent("""\
            from fastapi import APIRouter, Depends, HTTPException, Request, status

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.auth import get_current_user
            from __PACKAGE_NAME__.application.dto.auth_dto import LoginRequestDTO, RefreshTokenDTO, RegisterUserDTO


            router = APIRouter(prefix="/auth", tags=["auth"])


            @router.post("/register")
            async def register_user(payload: RegisterUserDTO, request: Request):
                try:
                    user = await request.app.state.container.auth_service.register_user(payload)
                except ValueError as exc:
                    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
                return success_response(message="User registered successfully", data=user.model_dump())


            @router.post("/login")
            async def login(payload: LoginRequestDTO, request: Request):
                result = await request.app.state.container.auth_service.login(payload)
                if result is None:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
                return success_response(message="Login successful", data=result.model_dump())


            @router.post("/refresh")
            async def refresh(payload: RefreshTokenDTO, request: Request):
                result = await request.app.state.container.auth_service.refresh_tokens(payload.refresh_token)
                if result is None:
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
                return success_response(message="Token refreshed successfully", data=result.model_dump())


            @router.post("/logout")
            async def logout(payload: RefreshTokenDTO, request: Request):
                revoked = await request.app.state.container.auth_service.logout(payload.refresh_token)
                return success_response(message="Logout successful", data={"revoked": revoked})


            @router.get("/me")
            async def me(current_user=Depends(get_current_user)):
                return success_response(message="Current user retrieved successfully", data=current_user.model_dump())
        """),
        "src/__PACKAGE_NAME__/api/routes/system.py": dedent("""\
            from fastapi import APIRouter, Request

            from corewishlib.responses import success_response

            from __PACKAGE_NAME__.api.dependencies.authorization import authorize_route


            router = APIRouter(prefix="/system", tags=["system"])


            @router.get("/info")
            async def get_system_info(request: Request):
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


            @authorize_route(router.get, "/admin-only", roles=("admin",))
            async def admin_only():
                return success_response(message="Admin access granted", data={"authorized": True})
        """),
        "src/__PACKAGE_NAME__/domain/entities/refresh_token_session.py": dedent("""\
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
        """),
        "src/__PACKAGE_NAME__/domain/repositories/refresh_token_session_repository.py": dedent("""\
            from abc import ABC, abstractmethod

            from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession


            class RefreshTokenSessionRepository(ABC):
                @abstractmethod
                async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
                    raise NotImplementedError

                @abstractmethod
                async def get_active(self, token_id: str) -> RefreshTokenSession | None:
                    raise NotImplementedError

                @abstractmethod
                async def revoke(self, token_id: str) -> bool:
                    raise NotImplementedError

                @abstractmethod
                def set_redis_client(self, redis_client) -> None:
                    raise NotImplementedError
        """),
        "src/__PACKAGE_NAME__/application/services/auth_service.py": dedent("""\
            import hashlib
            from datetime import datetime, timezone
            from uuid import uuid4

            from corewishlib.auth import JWTManager, PasswordHasher

            from __PACKAGE_NAME__.application.dto.auth_dto import AuthTokenResponseDTO, AuthUserDTO, LoginRequestDTO, RegisterUserDTO
            from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
            from __PACKAGE_NAME__.domain.entities.user import User
            from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository
            from __PACKAGE_NAME__.domain.repositories.user_repository import UserRepository


            class AuthService:
                def __init__(
                    self,
                    user_repository: UserRepository,
                    refresh_token_session_repository: RefreshTokenSessionRepository,
                    jwt_manager: JWTManager,
                    password_hasher: PasswordHasher,
                ):
                    self.user_repository = user_repository
                    self.refresh_token_session_repository = refresh_token_session_repository
                    self.jwt_manager = jwt_manager
                    self.password_hasher = password_hasher

                async def register_user(self, payload: RegisterUserDTO) -> AuthUserDTO:
                    existing = await self.user_repository.get_by_email(payload.email)
                    if existing is not None:
                        raise ValueError("A user with this email already exists")
                    user = User(
                        id=str(uuid4()),
                        email=str(payload.email).lower(),
                        full_name=payload.full_name,
                        password_hash=self.password_hasher.hash_password(payload.password),
                        roles=["user"],
                        is_active=True,
                    )
                    return self._to_user_dto(await self.user_repository.add(user))

                async def login(self, payload: LoginRequestDTO) -> AuthTokenResponseDTO | None:
                    user = await self.user_repository.get_by_email(payload.email)
                    if user is None or not user.is_active:
                        return None
                    if not self.password_hasher.verify_password(payload.password, user.password_hash):
                        return None
                    user.last_login_at = datetime.utcnow()
                    user = await self.user_repository.update(user)
                    return await self._build_token_response(user)

                async def refresh_tokens(self, refresh_token: str) -> AuthTokenResponseDTO | None:
                    try:
                        payload = self.jwt_manager.verify_token(refresh_token, expected_type="refresh")
                    except Exception:
                        return None
                    session = await self.refresh_token_session_repository.get_active(payload["jti"])
                    if session is None or session.token_hash != self._hash_token(refresh_token):
                        return None
                    user = await self.user_repository.get_by_id(payload["sub"])
                    if user is None or not user.is_active:
                        return None
                    await self.refresh_token_session_repository.revoke(payload["jti"])
                    return await self._build_token_response(user)

                async def get_current_user(self, access_token: str) -> AuthUserDTO | None:
                    try:
                        payload = self.jwt_manager.verify_token(access_token, expected_type="access")
                    except Exception:
                        return None
                    user = await self.user_repository.get_by_id(payload["sub"])
                    if user is None or not user.is_active:
                        return None
                    return self._to_user_dto(user)

                async def logout(self, refresh_token: str) -> bool:
                    try:
                        payload = self.jwt_manager.verify_token(refresh_token, expected_type="refresh")
                    except Exception:
                        return False
                    session = await self.refresh_token_session_repository.get_active(payload["jti"])
                    if session is None or session.token_hash != self._hash_token(refresh_token):
                        return False
                    return await self.refresh_token_session_repository.revoke(payload["jti"])

                async def _build_token_response(self, user: User) -> AuthTokenResponseDTO:
                    token_pair = self.jwt_manager.create_token_pair(subject=user.id, username=user.email, roles=user.roles)
                    refresh_payload = self.jwt_manager.verify_token(token_pair.refresh_token, expected_type="refresh")
                    await self.refresh_token_session_repository.add(
                        RefreshTokenSession(
                            id=refresh_payload["jti"],
                            user_id=user.id,
                            token_hash=self._hash_token(token_pair.refresh_token),
                            expires_at=datetime.fromtimestamp(refresh_payload["exp"], tz=timezone.utc).replace(tzinfo=None),
                            created_at=datetime.utcnow(),
                            revoked_at=None,
                        )
                    )
                    return AuthTokenResponseDTO(
                        access_token=token_pair.access_token,
                        refresh_token=token_pair.refresh_token,
                        token_type=token_pair.token_type,
                        expires_in=token_pair.expires_in,
                        refresh_expires_in=token_pair.refresh_expires_in,
                        user=self._to_user_dto(user),
                    )

                def _hash_token(self, token: str) -> str:
                    return hashlib.sha256(token.encode("utf-8")).hexdigest()

                def _to_user_dto(self, user: User) -> AuthUserDTO:
                    return AuthUserDTO(
                        id=user.id,
                        email=user.email,
                        full_name=user.full_name,
                        roles=user.roles,
                        is_active=user.is_active,
                        created_at=user.created_at,
                        last_login_at=user.last_login_at,
                    )
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/models/__init__.py": dedent("""\
            from __PACKAGE_NAME__.infrastructure.database.models.refresh_token_session_model import RefreshTokenSessionModel
            from __PACKAGE_NAME__.infrastructure.database.models.sample_item_model import SampleItemModel
            from __PACKAGE_NAME__.infrastructure.database.models.user_model import UserModel

            __all__ = ["RefreshTokenSessionModel", "SampleItemModel", "UserModel"]
        """),
        "src/__PACKAGE_NAME__/infrastructure/database/models/refresh_token_session_model.py": dedent("""\
            from sqlalchemy import Column, DateTime, String

            from __PACKAGE_NAME__.infrastructure.database.base import Base


            class RefreshTokenSessionModel(Base):
                __tablename__ = "refresh_token_sessions"

                id = Column(String(64), primary_key=True)
                user_id = Column(String(36), nullable=False, index=True)
                token_hash = Column(String(128), nullable=False)
                expires_at = Column(DateTime, nullable=False)
                created_at = Column(DateTime, nullable=False)
                revoked_at = Column(DateTime, nullable=True)
        """),
        "src/__PACKAGE_NAME__/infrastructure/repositories/sqlalchemy_refresh_token_session_repository.py": dedent("""\
            import json
            from datetime import datetime

            from __PACKAGE_NAME__.domain.entities.refresh_token_session import RefreshTokenSession
            from __PACKAGE_NAME__.domain.repositories.refresh_token_session_repository import RefreshTokenSessionRepository
            from __PACKAGE_NAME__.infrastructure.database.models.refresh_token_session_model import RefreshTokenSessionModel


            class SQLAlchemyRefreshTokenSessionRepository(RefreshTokenSessionRepository):
                def __init__(self, session_factory, redis_client=None, redis_prefix: str = "refresh_session:"):
                    self.session_factory = session_factory
                    self.redis_client = redis_client
                    self.redis_prefix = redis_prefix

                def set_redis_client(self, redis_client) -> None:
                    self.redis_client = redis_client

                async def add(self, session: RefreshTokenSession) -> RefreshTokenSession:
                    with self.session_factory() as db:
                        model = RefreshTokenSessionModel(
                            id=session.id,
                            user_id=session.user_id,
                            token_hash=session.token_hash,
                            expires_at=session.expires_at,
                            created_at=session.created_at,
                            revoked_at=session.revoked_at,
                        )
                        db.add(model)
                        db.commit()
                    await self._cache(session)
                    return session

                async def get_active(self, token_id: str) -> RefreshTokenSession | None:
                    cached = await self._get_cached(token_id)
                    if cached is not None:
                        return cached
                    with self.session_factory() as db:
                        model = db.query(RefreshTokenSessionModel).filter_by(id=token_id).first()
                        if model is None or model.revoked_at is not None or model.expires_at <= datetime.utcnow():
                            return None
                        session = self._to_domain(model)
                    await self._cache(session)
                    return session

                async def revoke(self, token_id: str) -> bool:
                    revoked = False
                    with self.session_factory() as db:
                        model = db.query(RefreshTokenSessionModel).filter_by(id=token_id).first()
                        if model is not None and model.revoked_at is None:
                            model.revoked_at = datetime.utcnow()
                            db.commit()
                            revoked = True
                    await self._delete_cached(token_id)
                    return revoked

                async def _cache(self, session: RefreshTokenSession) -> None:
                    if self.redis_client is None:
                        return
                    ttl = int((session.expires_at - datetime.utcnow()).total_seconds())
                    if ttl <= 0:
                        return
                    payload = json.dumps(
                        {
                            "id": session.id,
                            "user_id": session.user_id,
                            "token_hash": session.token_hash,
                            "expires_at": session.expires_at.isoformat(),
                            "created_at": session.created_at.isoformat(),
                            "revoked_at": session.revoked_at.isoformat() if session.revoked_at else None,
                        }
                    )
                    await self.redis_client.setex(f"{self.redis_prefix}{session.id}", ttl, payload)

                async def _get_cached(self, token_id: str) -> RefreshTokenSession | None:
                    if self.redis_client is None:
                        return None
                    raw = await self.redis_client.get(f"{self.redis_prefix}{token_id}")
                    if not raw:
                        return None
                    data = json.loads(raw)
                    revoked_at = data["revoked_at"]
                    if revoked_at is not None:
                        return None
                    return RefreshTokenSession(
                        id=data["id"],
                        user_id=data["user_id"],
                        token_hash=data["token_hash"],
                        expires_at=datetime.fromisoformat(data["expires_at"]),
                        created_at=datetime.fromisoformat(data["created_at"]),
                        revoked_at=datetime.fromisoformat(revoked_at) if revoked_at else None,
                    )

                async def _delete_cached(self, token_id: str) -> None:
                    if self.redis_client is None:
                        return
                    await self.redis_client.delete(f"{self.redis_prefix}{token_id}")

                def _to_domain(self, model: RefreshTokenSessionModel) -> RefreshTokenSession:
                    return RefreshTokenSession(
                        id=model.id,
                        user_id=model.user_id,
                        token_hash=model.token_hash,
                        expires_at=model.expires_at,
                        created_at=model.created_at,
                        revoked_at=model.revoked_at,
                    )
        """),
        "src/__PACKAGE_NAME__/infrastructure/bootstrap/container.py": dedent("""\
            from corewishlib.auth import JWTManager, PasswordHasher
            from corewishlib.process import HealthTracker

            from __PACKAGE_NAME__.application.services.auth_service import AuthService
            from __PACKAGE_NAME__.application.services.sample_item_service import SampleItemService
            from __PACKAGE_NAME__.infrastructure.database.session import SessionLocal
            from __PACKAGE_NAME__.infrastructure.integrations.consul_client import create_consul_service
            from __PACKAGE_NAME__.infrastructure.integrations.minio_client import create_minio_service
            from __PACKAGE_NAME__.infrastructure.integrations.rabbitmq_client import create_rabbitmq_publisher
            from __PACKAGE_NAME__.infrastructure.integrations.redis_client import create_redis_client
            from __PACKAGE_NAME__.infrastructure.integrations.vectordb_client import create_vector_db_service
            from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_refresh_token_session_repository import SQLAlchemyRefreshTokenSessionRepository
            from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_sample_item_repository import SQLAlchemySampleItemRepository
            from __PACKAGE_NAME__.infrastructure.repositories.sqlalchemy_user_repository import SQLAlchemyUserRepository


            class ServiceContainer:
                def __init__(self, settings):
                    self.settings = settings
                    self.health_tracker = HealthTracker()
                    self.jwt_manager = JWTManager(
                        secret_key=settings.AUTH_JWT_SECRET_KEY,
                        algorithm=settings.AUTH_JWT_ALGORITHM,
                        issuer=settings.AUTH_JWT_ISSUER,
                        audience=settings.AUTH_JWT_AUDIENCE,
                        access_token_expire_minutes=settings.AUTH_ACCESS_TOKEN_EXPIRE_MINUTES,
                        refresh_token_expire_days=settings.AUTH_REFRESH_TOKEN_EXPIRE_DAYS,
                    )
                    self.password_hasher = PasswordHasher()
                    self.user_repository = SQLAlchemyUserRepository(SessionLocal)
                    self.refresh_token_session_repository = SQLAlchemyRefreshTokenSessionRepository(
                        SessionLocal,
                        redis_client=None,
                        redis_prefix=settings.REDIS_REFRESH_SESSION_PREFIX,
                    )
                    self.sample_item_repository = SQLAlchemySampleItemRepository(SessionLocal)
                    self.auth_service = AuthService(
                        user_repository=self.user_repository,
                        refresh_token_session_repository=self.refresh_token_session_repository,
                        jwt_manager=self.jwt_manager,
                        password_hasher=self.password_hasher,
                    )
                    self.sample_item_service = SampleItemService(self.sample_item_repository)
                    self.redis_client = None
                    self.rabbitmq_publisher = None
                    self.minio_service = None
                    self.vector_db_service = None
                    self.consul_service = None

                async def startup(self):
                    self.redis_client = await self._track_async("redis", self.settings.ENABLE_REDIS, create_redis_client(self.settings))
                    self.refresh_token_session_repository.set_redis_client(self.redis_client)
                    self.minio_service = await self._track_async("minio", self.settings.ENABLE_MINIO, create_minio_service(self.settings))
                    self.vector_db_service = await self._track_async("vector_db", self.settings.ENABLE_VECTOR_DB, create_vector_db_service(self.settings))
                    self.consul_service = await self._track_async("consul", self.settings.ENABLE_CONSUL, create_consul_service(self.settings))
                    self.rabbitmq_publisher = await self._track_async("rabbitmq", self.settings.ENABLE_RABBITMQ, create_rabbitmq_publisher(self.settings))

                async def shutdown(self):
                    if self.vector_db_service is not None:
                        await self.vector_db_service.close()
                    if self.rabbitmq_publisher is not None:
                        self.rabbitmq_publisher.close()
                    if self.minio_service is not None:
                        self.minio_service.close()

                async def _track_async(self, component: str, enabled: bool, awaitable):
                    if not enabled:
                        return None
                    self.health_tracker.set_initializing(component)
                    try:
                        result = await awaitable
                        if result is None:
                            self.health_tracker.set_unhealthy(component, "enabled but not configured")
                        else:
                            self.health_tracker.set_healthy(component)
                        return result
                    except Exception as exc:
                        self.health_tracker.set_unhealthy(component, str(exc))
                        return None

                def integration_summary(self) -> dict:
                    return {
                        "database": True,
                        "refresh_session_store": True,
                        "redis": self.redis_client is not None,
                        "rabbitmq": self.rabbitmq_publisher is not None,
                        "minio": self.minio_service is not None,
                        "vector_db": self.vector_db_service is not None,
                        "consul": self.consul_service is not None,
                    }
        """),
    })

    if include_docker:
        templates.update({
            ".dockerignore": dedent("""\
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
            """),
            "Dockerfile": dedent("""\
                FROM python:3.11-slim

                WORKDIR /app

                COPY pyproject.toml README.md ./
                COPY src ./src
                COPY alembic.ini ./
                COPY alembic ./alembic
                COPY scripts ./scripts
                COPY main.py ./

                RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -e .

                EXPOSE 8000

                CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
            """),
            "docker-compose.yml": dedent("""\
                services:
                  api:
                    build:
                      context: .
                    ports:
                      - "8000:8000"
                    env_file:
                      - .env
                    volumes:
                      - ./:/app
                    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
            """),
        })

    if include_devcontainer:
        templates.update({
            ".devcontainer/devcontainer.json": dedent("""\
                {
                  "name": "__SERVICE_NAME__",
                  "build": {
                    "dockerfile": "Dockerfile",
                    "context": ".."
                  },
                  "workspaceFolder": "/workspace",
                  "remoteUser": "vscode",
                  "forwardPorts": [8000],
                  "postCreateCommand": "pip install -e .",
                  "customizations": {
                    "vscode": {
                      "extensions": [
                        "ms-python.python",
                        "ms-python.vscode-pylance"
                      ]
                    }
                  }
                }
            """),
            ".devcontainer/Dockerfile": dedent("""\
                FROM mcr.microsoft.com/devcontainers/python:1-3.11-bullseye

                WORKDIR /workspace
            """),
        })

    _apply_feature_flags(
        templates,
        include_persistence=include_persistence,
        include_auth=include_auth,
        include_docker=include_docker,
        include_redis=include_redis,
        include_rabbitmq=include_rabbitmq,
        include_minio=include_minio,
        include_vectordb=include_vectordb,
        include_consul=include_consul,
        include_opensearch=include_opensearch,
        include_tracing=include_tracing,
    )

    templates.pop("src/__PACKAGE_NAME__/infrastructure/repositories/in_memory_token_blocklist.py", None)

    return templates
