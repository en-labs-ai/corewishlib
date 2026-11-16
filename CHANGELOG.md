# Changelog

## 3.4.0

A hardening and modernization release: bug fixes across the library, async database support, real resilience policies, a test suite, and a new `corewishlib.ai` module for tool calling and agents. Everything is additive unless listed under **Behavior changes**.

### New

- **`corewishlib.ai`** — LLM tool calling and agents
  - `@tool` / `ToolRegistry`: JSON Schema from a function's signature and docstring; export to Anthropic, OpenAI-compatible and LangChain formats; a hidden `context` parameter for trusted per-request data
  - `Agent`: provider-neutral tool loop with concurrent tool execution, iteration cap, token usage, and an audit trail of tool calls
  - `AnthropicChatModel` (Claude, official SDK) and `OpenAIChatModel` (OpenAI and any compatible server via `base_url`)
  - `create_langgraph_agent` / `run_langgraph_agent` / `to_langchain_tools`: LangGraph agents built from the same tools
  - `ScriptedChatModel` for deterministic tests
  - extras: `ai`, `ai-openai`, `langgraph` (Python 3.10+)
- **Async database**: `AsyncRepositoryBase`, `UnitOfWork`, `async_session_scope`, `create_async_session_factory`, `get_async_engine`, `dispose_async_engines` (extra: `database-async`)
- **Sync database**: `create_session_factory`, `session_scope`, `dispose_engines`; `RepositoryBase(..., auto_commit=False)`
- **Resilience**: `CircuitBreakerPolicy` (closed/open/half-open) with `CircuitOpenError`, `with_timeout`, `backoff_delay`; `retry_with_backoff(jitter=...)`
- **Crypto**: `AESGCMCipher` (AES-256-GCM, authenticated, optional associated data)
- **Middlewares**: `SecurityHeadersMiddleware` (+ `MiddlewareStack.apply(security_headers=True, hsts=...)`); `RateLimitMiddleware(key_func=..., trust_forwarded_for=...)` and `X-RateLimit-*` headers
- **Validation**: `between`, `is_in`, `greater_than_or_equal`, `less_than_or_equal`, `.when(condition)`, `validate_and_raise()`, `ValidationResult.to_errors()`; async validators are awaited by `ValidationBehavior`
- **Exceptions**: `CommonException(..., errors=[...])` for structured details; `ValidationException` carries every failed field
- **Responses**: `DataResponse[T]`, `ListResponse[T]`, `PaginatedResponse[T]` generics for typed OpenAPI schemas; `ErrorResponse.request_id` / `errors`
- **Cache**: `@cached` stampede protection, `func.invalidate(...)` / `func.invalidate_all()`, `MemoryBackend(max_size=...)`, `RedisBackend(serializer="json")`
- **Pagination**: `paginate_select()` for SQLAlchemy 2.0 `select()` with sync or async sessions
- **Config**: `SettingsLoader(env_prefix=...)` environment overrides
- **Health**: `HealthChecker(timeout=...)`; `DatabaseProbe` accepts async session factories; `probe_name` on database/RabbitMQ probes
- **Coordinator**: `stop()`, `wait_for_stop()`, `shutdown_timeout`
- **Routing**: `register_routes(..., strict=True)` / `register_websockets(..., strict=True)`
- **Redis**: `RedisPubSubManager.stop()`; `master_password` for Sentinel-discovered masters
- **RabbitMQ**: `ConsumerBase(routing_key=..., max_reconnect_attempts=...)`
- **Vector DB**: `count()`, `async with` support, `raise_on_error` and (Milvus) `flush_on_insert` config options
- **Helm**: `HelmChartGenerator.generate(chart_version=...)`; `values.yaml` now exposes env, secret env, probes, ingress TLS, service account, labels and annotations
- **Project generator**: `--ai` flag (assistant endpoint + tools + tests); security headers and strict route registration in the scaffold; generated projects pass their own `ruff check`
- **Tests and CI**: a pytest suite (`tests/`) now runs in CI on every supported Python version

### Fixed

- `RedisProbe` reported a failed async `PING` as healthy (and never awaited it)
- `RedisBackend.clear()` with a key prefix deleted nothing (the prefix was applied twice); pattern deletes used the blocking `KEYS` command
- `@cached` on methods never hit the cache across instances (`self` was part of the key)
- `CacheService.get_or_set` did not await lambdas returning coroutines
- Kubernetes manifests put the image tag in the Deployment/Service selector, which is immutable — every tag upgrade failed to apply
- `CORSMiddleware` sent an allowed-origin header to origins that were not allowed, reflected any origin when credentials were enabled with a wildcard, and swallowed non-preflight `OPTIONS` requests
- `ExceptionHandlerMiddleware` did not log unhandled exceptions
- `CompressionMiddleware` could return an already-consumed response body after a compression error; added `Vary: Accept-Encoding`
- `RepositoryBase` left the session unusable after a failed commit (no rollback)
- `CursorPaginator` compared typed columns with a string cursor (rejected by drivers that bind parameters server-side, e.g. asyncpg / psycopg 3)
- `scan_hashes` / `scan_keys` blocked the event loop while backing off
- `RedisPubSubManager` busy-polled an idle channel and could not be stopped
- `get_rabbitmq_client` spun without delay on unexpected errors; `ConsumerBase` reconnected only once; `RabbitMQPublisher` did not retry after a stale connection
- `Mediator.register_package` silently skipped a sibling `*_validator.py` whose own imports were broken (validation was then not applied)
- `TracingMiddleware` did not continue the caller's trace (`traceparent` was ignored) despite documenting it
- `BaseCoordinator` swallowed failures (process exited 0) and could not be stopped while `run()` was awaiting; `run_coordinator()` crashed with coordinators whose `start()` is blocking
- `cleanup_old_files` used `ctime`, which is not the file age on Unix
- `get_engine` failed for in-memory SQLite (pool sizing arguments)
- Helm charts were not templated: the manifests were written with every value hard-coded and `values.yaml` was ignored, so `--set` / `-f` had no effect; the namespace was fixed at generation time
- Vector DB services called the blocking Milvus/Weaviate SDKs directly inside `async` methods, stalling the event loop for the duration of every search/insert
- `MilvusVectorDBService` ignored a non-default connection `alias` when opening the collection
- Vector inputs given as a list of tuples or numpy rows were mis-read as a single flat vector
- `WeaviateVectorDBService` leaked its connection when collection setup failed; `VectorDBService` recursed infinitely on attribute access after a failed constructor
- `import corewishlib.storage` required `minio` even when only the vector DB (or vice versa) was used
- OpenSearch handler disabled TLS warnings for the whole process at import time, and retried non-200 bulk responses without delay
- Deprecated `asyncio.iscoroutinefunction` usage (removed in Python 3.16)
- Generated projects pinned a stale `corewishlib` version and failed their own lint configuration

### Behavior changes

- `PasswordHasher` default work factor is 600,000 iterations (was 390,000). Existing hashes verify unchanged; `needs_rehash()` now returns True for them
- `JWTManager`: `extra_claims` can no longer override registered claims (`sub`, `exp`, `token_type`, ...); tokens without `exp` are rejected
- `EventBus`: handlers registered for a base event class also receive subclass events
- `BaseCoordinator.start()` re-raises failures from `initialize()` / `run()` after cleanup
- `RequestIDMiddleware` replaces malformed incoming ids (unexpected characters or longer than 128) with a new UUID
- `HealthChecker.add()` rejects duplicate probe names; probes time out after 5 seconds by default
- `retry_with_backoff` waits are jittered by default (`jitter=False` restores fixed delays)
- Error bodies from `ExceptionHandlerMiddleware` use the exception's own `error_code` and may include `request_id` and `errors`
- Helm chart output changed shape: resources use the release namespace instead of `ServiceConfig.namespace`, `hpa.yaml` / `ingress.yaml` are always written (toggled by values), and custom labels moved to `extraLabels`
- Kubernetes `ServiceConfig.selector_labels` no longer contains `version` (use `pod_labels`). Deployments created by earlier versions must be recreated once, because their selector cannot be changed in place
