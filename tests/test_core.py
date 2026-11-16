"""Framework-free modules: cache, CQRS + validation, events, mapping, resilience, auth, config."""

import asyncio
import json
from dataclasses import dataclass

import pytest

from corewishlib.cache import CacheService, KeyBuilder, MemoryBackend, RedisBackend, cached
from corewishlib.cqrs import Command, LoggingBehavior, Mediator
from corewishlib.events import DomainEvent, EventBus
from corewishlib.exceptions import ValidationException
from corewishlib.mapping import Mapper
from corewishlib.resilience import CircuitBreakerPolicy, CircuitOpenError, CircuitState, retry_with_backoff, with_timeout
from corewishlib.validation import ValidationBehavior, Validator


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

async def test_memory_backend_ttl_pattern_and_max_size():
    backend = MemoryBackend(max_size=2)
    await backend.set("a", 1)
    await backend.set("b", 2)
    await backend.set("c", 3)                       # evicts the oldest entry
    assert await backend.get("a") is None and await backend.get("c") == 3
    assert await backend.delete_pattern("b*") == 1
    await backend.set("short", 1, ttl=1)
    backend._store["short"] = (1, 0.0)              # force expiry without sleeping
    assert await backend.get("short") is None


async def test_cached_decorator_dedupes_concurrent_calls_and_invalidates():
    backend = MemoryBackend()
    calls = 0

    class Repo:
        @cached(backend, ttl=60)
        async def load(self, item_id: str) -> dict:
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.01)
            return {"id": item_id}

    # Two instances + concurrent callers share one entry (self is not part of the key).
    results = await asyncio.gather(*(Repo().load("1") for _ in range(5)))
    assert calls == 1 and all(r == {"id": "1"} for r in results)

    await Repo.load.invalidate(Repo(), "1")
    await Repo().load("1")
    assert calls == 2
    assert await Repo.load.invalidate_all() == 1


def test_key_builder_is_stable_and_argument_sensitive():
    def fn(a, b=2):
        return a

    builder = KeyBuilder("ns")
    assert builder.build(fn, (1,), {}) == builder.build(fn, (), {"a": 1, "b": 2})
    assert builder.build(fn, (1,), {}) != builder.build(fn, (2,), {})


async def test_cache_service_get_or_set_accepts_sync_async_and_lambda_factories():
    service = CacheService(MemoryBackend())

    async def async_factory():
        return "async"

    assert await service.get_or_set("k1", lambda: "sync") == "sync"
    assert await service.get_or_set("k2", async_factory) == "async"
    assert await service.get_or_set("k3", lambda: async_factory()) == "async"
    assert await service.get_or_set("k1", lambda: "other") == "sync"       # cached
    assert await service.exists("k1") and not await service.exists("nope")


async def test_redis_backend_prefix_clear_only_removes_own_keys():
    fakeredis = pytest.importorskip("fakeredis")
    client = fakeredis.FakeAsyncRedis()
    cache = RedisBackend(client, key_prefix="app:", serializer="json")
    await client.set("other", "keep")
    await cache.set("a", {"x": 1}, ttl=30)
    await cache.set("b", [1, 2])
    assert await cache.get("a") == {"x": 1} and await cache.exists("b")
    assert await cache.delete_pattern("a*") == 1
    await cache.clear()
    assert await cache.get("b") is None
    assert await client.get("other") == b"keep"      # keys outside the prefix survive
    assert await cache.ping() is True


# ---------------------------------------------------------------------------
# CQRS + validation
# ---------------------------------------------------------------------------

@dataclass
class CreateOrderCommand(Command):
    product_id: str
    quantity: int
    express: bool = False
    phone: str = ""


class CreateOrderCommandValidator(Validator):
    def __init__(self):
        super().__init__()
        self.rule_for("product_id", lambda c: c.product_id).not_empty().max_length(10)
        self.rule_for("quantity", lambda c: c.quantity).between(1, 100)
        self.rule_for("phone", lambda c: c.phone).not_empty().when(lambda c: c.express)


class CreateOrderHandler:
    async def handle(self, command: CreateOrderCommand) -> str:
        return f"{command.product_id}x{command.quantity}"


async def test_mediator_pipeline_validates_before_handler():
    mediator = Mediator()
    mediator.register(CreateOrderCommand, CreateOrderHandler())
    mediator.validators[CreateOrderCommand] = CreateOrderCommandValidator()
    mediator.add_behavior(LoggingBehavior())
    mediator.add_behavior(ValidationBehavior(mediator.validators))

    assert await mediator.send(CreateOrderCommand("p1", 2)) == "p1x2"

    with pytest.raises(ValidationException) as excinfo:
        await mediator.send(CreateOrderCommand("", 500, express=True))
    fields = [e["field"] for e in excinfo.value.errors]
    assert fields == ["product_id", "quantity", "phone"]
    assert excinfo.value.status_code == 422

    with pytest.raises(ValueError):
        mediator.register(CreateOrderCommand, CreateOrderHandler())      # one handler per message
    with pytest.raises(LookupError):
        await mediator.send(object())


def test_validator_rules_and_when_condition():
    validator = CreateOrderCommandValidator()
    assert validator.validate(CreateOrderCommand("p1", 1)).is_valid          # phone rule skipped
    assert not validator.validate(CreateOrderCommand("p1", 1, express=True)).is_valid

    extra = Validator()
    extra.rule_for("currency", lambda c: c["currency"]).is_in(["USD", "EUR"])
    extra.rule_for("email", lambda c: c["email"]).email()
    extra.rule_for("age", lambda c: c["age"]).greater_than_or_equal(18).less_than_or_equal(99)
    assert extra.validate({"currency": "USD", "email": "a@b.co", "age": 18}).is_valid
    result = extra.validate({"currency": "GBP", "email": "nope", "age": 17})
    assert [f.field for f in result.failures] == ["currency", "email", "age"]
    with pytest.raises(ValidationException):
        extra.validate_and_raise({"currency": "GBP", "email": "a@b.co", "age": 30})


# ---------------------------------------------------------------------------
# Events + mapping
# ---------------------------------------------------------------------------

@dataclass
class UserCreated(DomainEvent):
    user_id: str = ""


async def test_event_bus_dispatches_to_type_and_base_handlers_and_isolates_errors():
    bus = EventBus()
    seen = []

    @bus.subscribe(UserCreated)
    async def exact(event):
        seen.append("exact")

    @bus.subscribe(UserCreated)
    async def broken(event):
        raise RuntimeError("boom")

    bus.register(DomainEvent, lambda event: seen.append("audit"))       # sync handler on the base class

    await bus.publish(UserCreated(user_id="1"))
    assert seen == ["exact", "audit"]
    assert UserCreated(user_id="1").to_dict()["event_name"] == "UserCreated"


def test_mapper_maps_fields_computed_values_and_subclasses():
    @dataclass
    class Order:
        id: int
        items: list

    @dataclass
    class SpecialOrder(Order):
        pass

    @dataclass
    class OrderDTO:
        id: int
        item_count: int

    mapper = Mapper().create_map(Order, OrderDTO, extra={"item_count": lambda o: len(o.items)})
    assert mapper.map(Order(1, [1, 2]), OrderDTO) == OrderDTO(1, 2)
    assert mapper.map(SpecialOrder(2, []), OrderDTO) == OrderDTO(2, 0)   # base-class profile
    assert len(mapper.map_many([Order(1, []), Order(2, [])], OrderDTO)) == 2
    with pytest.raises(LookupError):
        mapper.map("text", OrderDTO)


# ---------------------------------------------------------------------------
# Resilience
# ---------------------------------------------------------------------------

async def test_retry_with_backoff_async_and_sync():
    attempts = 0

    @retry_with_backoff(max_retries=3, base=0, exceptions=(ConnectionError,))
    async def flaky():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ConnectionError("down")
        return "ok"

    assert await flaky() == "ok" and attempts == 3

    @retry_with_backoff(max_retries=1, base=0, exceptions=(ConnectionError,))
    def always_fails():
        raise ConnectionError("still down")

    with pytest.raises(ConnectionError):
        always_fails()

    @retry_with_backoff(max_retries=3, base=0, exceptions=(ConnectionError,))
    def wrong_error():
        raise KeyError("not retried")

    with pytest.raises(KeyError):
        wrong_error()


async def test_circuit_breaker_opens_then_recovers():
    breaker = CircuitBreakerPolicy(name="svc", failure_threshold=2, recovery_timeout=0.05)
    healthy = False

    @breaker
    async def call():
        if not healthy:
            raise ConnectionError("down")
        return "ok"

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await call()
    assert breaker.state is CircuitState.OPEN
    with pytest.raises(CircuitOpenError):
        await call()                               # fails fast, dependency not called

    await asyncio.sleep(0.06)
    assert breaker.state is CircuitState.HALF_OPEN
    healthy = True
    assert await call() == "ok"                    # trial call closes the circuit
    assert breaker.state is CircuitState.CLOSED


async def test_with_timeout_raises_builtin_timeout_error():
    @with_timeout(0.01)
    async def slow():
        await asyncio.sleep(1)

    with pytest.raises(TimeoutError):
        await slow()


# ---------------------------------------------------------------------------
# Auth, crypto, config
# ---------------------------------------------------------------------------

def test_jwt_round_trip_and_protected_claims():
    pytest.importorskip("jwt")
    from corewishlib.auth import JWTManager

    manager = JWTManager(secret_key="x" * 40, issuer="svc", audience="clients")
    token = manager.create_access_token("user-1", roles=["admin"], extra_claims={"tenant": "t1", "sub": "attacker"})
    payload = manager.verify_token(token, expected_type="access")
    assert payload["sub"] == "user-1" and payload["tenant"] == "t1"      # extra claims cannot override sub
    assert payload["roles"] == ["admin"]

    pair = manager.create_token_pair("user-1")
    with pytest.raises(ValueError):
        manager.verify_token(pair.refresh_token, expected_type="access")
    assert manager.try_decode("garbage") is None
    assert JWTManager(secret_key="y" * 40).try_decode(token) is None      # wrong key


def test_password_hasher_verifies_and_flags_old_work_factor():
    from corewishlib.auth import PasswordHasher

    hasher = PasswordHasher(iterations=1000)
    hashed = hasher.hash_password("s3cret")
    assert hasher.verify_password("s3cret", hashed) and not hasher.verify_password("wrong", hashed)
    assert not hasher.needs_rehash(hashed)
    assert PasswordHasher(iterations=2000).needs_rehash(hashed)
    assert PasswordHasher().iterations == 600000


def test_aes_gcm_detects_tampering_and_cbc_still_decrypts():
    pytest.importorskip("Crypto")
    import base64

    from corewishlib.crypto import AESCipher, AESGCMCipher

    gcm = AESGCMCipher("key")
    token = gcm.encrypt("hello", associated_data="user:1")
    assert gcm.decrypt(token, associated_data="user:1") == "hello"
    with pytest.raises(ValueError):
        gcm.decrypt(token, associated_data="user:2")
    raw = bytearray(base64.b64decode(token))
    raw[-1] ^= 1
    with pytest.raises(ValueError):
        gcm.decrypt(base64.b64encode(bytes(raw)).decode(), associated_data="user:1")

    cbc = AESCipher("key")
    assert cbc.decrypt(cbc.encrypt("legacy")) == "legacy"


def test_settings_loader_env_override(tmp_path, monkeypatch):
    from corewishlib.config import SettingsLoader

    (tmp_path / "application_settings.json").write_text(json.dumps({"database": {"host": "file-host", "port": 5432}}))
    loader = SettingsLoader(search_paths=[str(tmp_path)], auto_discover=False, env_prefix="APP_")
    assert loader.get("database.host") == "file-host"
    monkeypatch.setenv("APP_DATABASE__HOST", "env-host")
    assert loader.get("database.host") == "env-host"
    assert loader.get("database.port") == 5432 and loader.get("missing.key", "default") == "default"
