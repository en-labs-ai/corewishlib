"""FastAPI middlewares, responses, health, database (sync + async), pagination, kubernetes, coordinator."""

import asyncio

import pytest

fastapi = pytest.importorskip("fastapi")
sqlalchemy = pytest.importorskip("sqlalchemy")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Column, Integer, String, select  # noqa: E402
from sqlalchemy.orm import declarative_base  # noqa: E402

from corewishlib.exceptions import NotFoundException, ValidationException  # noqa: E402
from corewishlib.health import DatabaseProbe, HealthChecker, ProbeResult, ProbeStatus, RedisProbe  # noqa: E402
from corewishlib.middlewares import MiddlewareStack  # noqa: E402
from corewishlib.pagination import CursorPaginator, CursorParams, OffsetPaginator, PageParams, paginate_select  # noqa: E402
from corewishlib.responses import DataResponse, PaginatedResponse, success_response  # noqa: E402

Base = declarative_base()


class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)


# ---------------------------------------------------------------------------
# Middlewares
# ---------------------------------------------------------------------------

def _app(**stack_options) -> FastAPI:
    app = FastAPI()
    MiddlewareStack.apply(app, service_name="svc", **stack_options)

    @app.get("/ok")
    async def ok():
        return success_response(data={"value": "x" * 2000})

    @app.get("/missing")
    async def missing():
        raise NotFoundException("no such thing")

    @app.get("/invalid")
    async def invalid():
        raise ValidationException("bad input", errors=[{"field": "name", "message": "required"}])

    @app.get("/boom")
    async def boom():
        raise RuntimeError("secret internal detail")

    return app


def test_stack_health_request_id_and_security_headers():
    client = TestClient(_app(security_headers=True))

    health = client.get("/health")
    assert health.status_code == 200 and health.json()["status"] == "healthy"

    response = client.get("/ok", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"

    # A malformed inbound id is replaced instead of being echoed into logs/headers.
    forged = client.get("/ok", headers={"X-Request-ID": "bad id\twith spaces"})
    assert forged.headers["X-Request-ID"] != "bad id\twith spaces"


def test_exception_handler_shapes_errors_and_hides_internals():
    client = TestClient(_app(), raise_server_exceptions=False)

    not_found = client.get("/missing", headers={"X-Request-ID": "req-1"})
    assert not_found.status_code == 404
    assert not_found.json()["detail"] == "no such thing" and not_found.json()["request_id"] == "req-1"

    invalid = client.get("/invalid")
    assert invalid.status_code == 422 and invalid.json()["errors"][0]["field"] == "name"

    crash = client.get("/boom")
    assert crash.status_code == 500
    assert "secret internal detail" not in crash.text and "traceback" not in crash.json()

    debug = TestClient(_app(debug=True), raise_server_exceptions=False).get("/boom")
    assert "secret internal detail" in debug.json()["detail"] and "RuntimeError" in debug.json()["traceback"]


def test_cors_allows_listed_origin_and_rejects_others():
    client = TestClient(_app(cors_origins=["https://app.example.com"], cors_allow_credentials=True))

    allowed = client.get("/ok", headers={"Origin": "https://app.example.com"})
    assert allowed.headers["access-control-allow-origin"] == "https://app.example.com"
    assert allowed.headers["access-control-allow-credentials"] == "true"

    blocked = client.get("/ok", headers={"Origin": "https://evil.example.com"})
    assert "access-control-allow-origin" not in blocked.headers

    preflight = client.options(
        "/ok", headers={"Origin": "https://app.example.com", "Access-Control-Request-Method": "GET"},
    )
    assert preflight.status_code == 200


def test_rate_limit_auth_and_compression():
    client = TestClient(_app(rate_limit=True, rate_limit_rpm=2, compression=True))
    first = client.get("/ok", headers={"Accept-Encoding": "gzip"})
    assert first.headers["content-encoding"] == "gzip" and "Accept-Encoding" in first.headers["vary"]
    assert first.json()["data"]["value"].startswith("xxx")
    assert first.headers["X-RateLimit-Limit"] == "2"
    client.get("/ok")
    limited = client.get("/ok")
    assert limited.status_code == 429 and "Retry-After" in limited.headers
    assert client.get("/health").status_code == 200          # exempt path

    secured = TestClient(_app(auth=True, auth_keys=["k1"]))
    assert secured.get("/ok").status_code == 401
    assert secured.get("/ok", headers={"X-API-Key": "wrong"}).status_code == 401
    assert secured.get("/ok", headers={"X-API-Key": "k1"}).status_code == 200
    assert secured.get("/ok", headers={"Authorization": "Bearer k1"}).status_code == 200


def test_generic_responses_are_typed_in_openapi():
    from pydantic import BaseModel

    class UserDTO(BaseModel):
        id: int

    app = FastAPI()

    @app.get("/users/{user_id}", response_model=DataResponse[UserDTO])
    async def get_user(user_id: int):
        return DataResponse.ok(UserDTO(id=user_id))

    assert TestClient(app).get("/users/7").json()["data"] == {"id": 7}
    schema = app.openapi()["components"]["schemas"]
    assert any("UserDTO" in name and name != "UserDTO" for name in schema)   # DataResponse[UserDTO]

    page = PaginatedResponse[UserDTO].ok(items=[UserDTO(id=1)], total=41, page=1, page_size=20)
    assert page.total_pages == 3
    assert DataResponse.ok({"any": "payload"}).data == {"any": "payload"}     # untyped use still works


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

async def test_health_checker_aggregates_times_out_and_awaits_async_redis():
    class SlowProbe:
        name = "slow"

        async def check(self):
            await asyncio.sleep(1)

    class DegradedProbe:
        name = "degraded"

        async def check(self):
            return ProbeResult(name=self.name, status=ProbeStatus.DEGRADED)

    class AsyncRedis:
        def ping(self):                      # plain method returning an awaitable, like redis.asyncio
            async def _ping():
                return False
            return _ping()

    checker = HealthChecker(timeout=0.05).add(DegradedProbe())
    assert (await checker.check_all()).status is ProbeStatus.DEGRADED

    checker.add(SlowProbe()).add(RedisProbe(AsyncRedis()))
    report = await checker.check_all()
    assert report.status is ProbeStatus.UNHEALTHY
    assert "Timed out" in report.probes["slow"].message
    assert report.probes["redis"].status is ProbeStatus.UNHEALTHY     # False ping is no longer "healthy"
    with pytest.raises(ValueError):
        checker.add(DegradedProbe())


# ---------------------------------------------------------------------------
# Database (sync)
# ---------------------------------------------------------------------------

def test_sync_repository_recovers_after_failed_commit(tmp_path):
    from corewishlib.database import RepositoryBase, create_session_factory, dispose_engines, session_scope

    factory = create_session_factory(f"sqlite:///{tmp_path / 'sync.db'}")
    Base.metadata.create_all(factory.kw["bind"])
    try:
        with session_scope(factory) as session:
            repo = RepositoryBase(session, Item)
            repo.add(Item(name="a"))
            with pytest.raises(sqlalchemy.exc.IntegrityError):
                repo.add(Item(name="a"))                 # unique violation
            repo.add(Item(name="b"))                     # session is still usable (was rolled back)
            assert repo.count() == 2 and repo.exists(name="b")

        with pytest.raises(RuntimeError):
            with session_scope(factory) as session:
                session.add(Item(name="c"))
                raise RuntimeError("abort")
        with session_scope(factory) as session:
            assert RepositoryBase(session, Item).first_by(name="c") is None      # rolled back
    finally:
        dispose_engines()


async def test_database_probe_and_paginators_with_sync_session(tmp_path):
    from corewishlib.database import create_session_factory, dispose_engines, session_scope

    factory = create_session_factory(f"sqlite:///{tmp_path / 'page.db'}")
    Base.metadata.create_all(factory.kw["bind"])
    try:
        with session_scope(factory) as session:
            session.add_all([Item(name=f"item-{i:02d}") for i in range(25)])

        assert (await DatabaseProbe(factory).check()).is_healthy

        with session_scope(factory) as session:
            page = await OffsetPaginator().paginate(session.query(Item).order_by(Item.id), PageParams(page=3, page_size=10))
            assert page.total == 25 and len(page.items) == 5 and not page.has_next

            paginator = CursorPaginator(Item.id)
            first = await paginator.paginate(session.query(Item).order_by(Item.id), CursorParams(page_size=10))
            second = await paginator.paginate(
                session.query(Item).order_by(Item.id), CursorParams(cursor=first.next_cursor, page_size=10),
            )
            assert [i.id for i in second.items] == list(range(11, 21))

            selected = await paginate_select(session, select(Item).order_by(Item.id), PageParams(page=1, page_size=10))
            assert selected.total == 25 and selected.items[0].name == "item-00"
    finally:
        dispose_engines()


# ---------------------------------------------------------------------------
# Database (async)
# ---------------------------------------------------------------------------

async def test_async_repository_and_unit_of_work(tmp_path):
    pytest.importorskip("aiosqlite")
    pytest.importorskip("greenlet")
    from corewishlib.database import (
        AsyncRepositoryBase,
        UnitOfWork,
        async_session_scope,
        create_async_session_factory,
        dispose_async_engines,
        get_async_engine,
    )

    url = f"sqlite+aiosqlite:///{tmp_path / 'async.db'}"
    factory = create_async_session_factory(url)
    async with get_async_engine(url).begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    class ItemRepository(AsyncRepositoryBase[Item]):
        model_class = Item

    try:
        async with UnitOfWork(factory) as uow:
            await uow.repository(ItemRepository).add(Item(name="lost"))
            # no commit -> rolled back on exit

        async with UnitOfWork(factory) as uow:
            items = uow.repository(ItemRepository)
            created = await items.add(Item(name="kept"))
            assert created.id is not None                       # flushed: key available before commit
            await uow.commit()

        async with async_session_scope(factory) as session:
            items = ItemRepository(session)
            assert await items.count() == 1 and await items.first_by(name="lost") is None
            await items.update(created.id, name="renamed")
            with pytest.raises(AttributeError):
                await items.update(created.id, nmae="typo")
            page = await paginate_select(session, select(Item).order_by(Item.id), PageParams())
            assert page.total == 1 and page.items[0].name == "renamed"

        assert (await DatabaseProbe(factory).check()).is_healthy
        async with async_session_scope(factory) as session:
            assert await ItemRepository(session).delete(created.id) is True
    finally:
        await dispose_async_engines()


# ---------------------------------------------------------------------------
# Kubernetes + coordinator
# ---------------------------------------------------------------------------

def test_kubernetes_selector_is_stable_across_image_tags():
    from corewishlib.kubernetes import ManifestGenerator, ServiceConfig

    v1 = ManifestGenerator(ServiceConfig(name="api", image="repo/api", tag="1.0.0")).deployment()
    v2 = ManifestGenerator(ServiceConfig(name="api", image="repo/api", tag="2.0.0")).deployment()
    assert v1["spec"]["selector"] == v2["spec"]["selector"] == {"matchLabels": {"app": "api"}}
    assert v2["spec"]["template"]["metadata"]["labels"]["version"] == "2.0.0"


async def test_coordinator_stops_gracefully_and_reraises_failures():
    from corewishlib.coordinator import BaseCoordinator

    class Worker(BaseCoordinator):
        cleaned = False

        async def initialize(self):
            pass

        async def run(self):
            await self.wait_for_stop()

        async def cleanup(self):
            self.cleaned = True

    worker = Worker()
    lifecycle = asyncio.ensure_future(worker._lifecycle())
    await asyncio.sleep(0.01)
    worker.stop()
    await asyncio.wait_for(lifecycle, timeout=1)
    assert worker.cleaned and worker.running is False

    class Broken(Worker):
        async def run(self):
            raise RuntimeError("crashed")

    broken = Broken()
    with pytest.raises(RuntimeError):
        await broken._lifecycle()
    assert broken.cleaned
