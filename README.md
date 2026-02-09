# corewishlib

**A modular, production-ready Python utility library for backend microservices.**

Consolidates common patterns for configuration, logging, exceptions, database ORM, messaging (RabbitMQ/Redis), object storage (MinIO/S3), vector databases (Milvus), FastAPI middlewares, resilience patterns, service discovery, encryption, profiling, and more.

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

---

## 🚀 Features

- **Configuration**: JSON settings loader with multi-path fallback and dot-notation access
- **Logging**: Loguru-based file logging with rotation/compression + OpenSearch integration
- **Exceptions**: Standardized exception hierarchy for HTTP errors (401, 403, 404, 409, 429, 500, 503)
- **Responses**: Pydantic response models (BaseResponse, DataResponse, PaginatedResponse, ErrorResponse)
- **Database**: SQLAlchemy ORM with UUID base models, mixins (timestamps, soft-delete, retry, status), and generic repository
- **Messaging**: RabbitMQ (consumer/publisher with MassTransit support) + Redis (Sentinel, Pub/Sub, data access)
- **Storage**: MinIO/S3 async and sync services + Milvus vector database integration
- **Middlewares**: 7 FastAPI middlewares (auth, CORS, compression, exception handling, logging, rate limiting, health checks)
- **Resilience**: Exponential backoff, circuit breaker, retry queue
- **Service Discovery**: Consul integration for service lookup and KV store
- **Encryption**: AES-CBC encryption/decryption
- **Process Management**: Multiprocess manager, health tracker, signal handlers
- **Profiling**: Lightweight function and request profiling
- **Auto-Routing**: Automatic FastAPI route and WebSocket registration
- **DTOs**: Event/response DTOs with MassTransit envelope support
- **Helpers**: Async utils, file ops, web downloads, type converters, network utilities, collections, FPS counter

---

## 📦 Installation

### Core (minimal)
```bash
pip install corewishlib
```
Includes: `loguru`, `requests`

### With Optional Features
```bash
# FastAPI support
pip install corewishlib[fastapi]

# Database (SQLAlchemy)
pip install corewishlib[database]

# PostgreSQL support
pip install corewishlib[postgres]

# RabbitMQ messaging
pip install corewishlib[rabbitmq]

# Redis messaging
pip install corewishlib[redis]

# MinIO/S3 storage
pip install corewishlib[minio]

# Milvus vector database
pip install corewishlib[vectordb]

# OpenSearch logging
pip install corewishlib[opensearch]

# AES encryption
pip install corewishlib[crypto]

# Consul service discovery
pip install corewishlib[consul]

# Brotli compression
pip install corewishlib[compression]

# Everything
pip install corewishlib[all]
```

---

## 📚 Quick Start

### 1. Configuration

Load application settings from JSON files with fallback paths:

```python
from corewishlib.config import SettingsLoader, get_app_settings

# Initialize settings loader
settings = SettingsLoader(
    default_paths=["config/settings.json", "/etc/myapp/settings.json"],
    required=False
)

# Access with dot notation
db_host = settings.get("database.host", "localhost")
log_level = settings.get("logging.level", "INFO")

# Or use the global helper
settings = get_app_settings()
```

**Example `settings.json`:**
```json
{
  "database": {
    "host": "localhost",
    "port": 5432
  },
  "logging": {
    "level": "INFO"
  }
}
```

---

### 2. Logging

#### File Logging with Rotation
```python
from corewishlib.logging import setup_file_logging

setup_file_logging(
    log_dir="logs",
    app_name="my-service",
    rotation="500 MB",
    retention="30 days",
    compression="zip",
    level="INFO"
)

from loguru import logger
logger.info("Application started")
```

#### OpenSearch Integration
```python
from corewishlib.logging import OpenSearchConfig, OpenSearchHandler
from loguru import logger

config = OpenSearchConfig(
    hosts=["http://opensearch:9200"],
    index_prefix="logs-myapp",
    batch_size=100,
    flush_interval=10.0
)

handler = OpenSearchHandler(config)
logger.add(handler.sink, level="INFO")
```

---

### 3. Exceptions & Responses

#### Raise Standardized Exceptions
```python
from corewishlib.exceptions import (
    NotFoundException,
    ValidationException,
    AuthenticationException
)

def get_user(user_id: str):
    if not user_id:
        raise ValidationException("User ID is required")
    user = db.get(user_id)
    if not user:
        raise NotFoundException(f"User {user_id} not found")
    return user
```

#### Return Standardized Responses
```python
from fastapi import FastAPI
from corewishlib.responses import success_response, error_response, paginated_response

app = FastAPI()

@app.get("/users/{user_id}")
def get_user(user_id: str):
    user = {"id": user_id, "name": "John Doe"}
    return success_response(data=user, message="User retrieved successfully")

@app.get("/users")
def list_users(page: int = 1, per_page: int = 10):
    users = [{"id": "1", "name": "John"}, {"id": "2", "name": "Jane"}]
    return paginated_response(
        data=users,
        total=100,
        page=page,
        per_page=per_page
    )
```

**Response structure:**
```json
{
  "success": true,
  "message": "User retrieved successfully",
  "data": {"id": "123", "name": "John Doe"},
  "timestamp": "2025-02-09T10:30:00Z"
}
```

---

### 4. Database (SQLAlchemy)

#### Define Models
```python
from corewishlib.database import BaseModel, TimestampMixin, SoftDeleteMixin
from sqlalchemy import Column, String

class User(BaseModel, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"
    
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
```

#### Use Repository Pattern
```python
from corewishlib.database import RepositoryBase, get_session_factory

SessionLocal = get_session_factory("postgresql://user:pass@localhost/mydb")

class UserRepository(RepositoryBase):
    def __init__(self):
        super().__init__(User, SessionLocal())
    
    def find_by_email(self, email: str):
        return self.filter_by(email=email).first()

# Usage
repo = UserRepository()
user = repo.create({"name": "John Doe", "email": "john@example.com"})
all_users = repo.get_all(limit=10, offset=0)
user = repo.get_by_id("uuid-here")
repo.update(user.id, {"name": "Jane Doe"})
repo.delete(user.id)  # Soft delete if mixin is used
```

---

### 5. RabbitMQ Messaging

#### Publisher (MassTransit-compatible)
```python
from corewishlib.messaging.rabbitmq import RabbitMQPublisher, RabbitMQSettings

settings = RabbitMQSettings.from_dict({
    "host": "rabbitmq",
    "port": 5672,
    "username": "guest",
    "password": "guest"
})

publisher = RabbitMQPublisher(settings, exchange_name="events")

# Publish message
publisher.publish(
    message={"user_id": "123", "action": "created"},
    routing_key="user.created",
    message_type="MyApp:UserCreated"
)
```

#### Consumer
```python
from corewishlib.messaging.rabbitmq import ConsumerBase

class UserEventConsumer(ConsumerBase):
    def __init__(self):
        super().__init__(
            settings=settings,
            exchange_name="events",
            exchange_type="topic",
            queue_name="user-service-queue",
            routing_keys=["user.*"]
        )
    
    def process_message(self, channel, method, properties, body):
        print(f"Received: {body}")
        channel.basic_ack(delivery_tag=method.delivery_tag)

consumer = UserEventConsumer()
consumer.start()
```

---

### 6. Redis

#### Pub/Sub Manager
```python
from corewishlib.messaging.redis import RedisPubSubManager

manager = RedisPubSubManager(
    connection_string="redis://localhost:6379/0"
)

def message_handler(channel: str, message: str):
    print(f"[{channel}] {message}")

manager.subscribe("notifications", message_handler)
manager.start()

# Publish from another process
import redis
r = redis.Redis()
r.publish("notifications", "Hello World")
```

#### Data Access (Hash Scanning)
```python
from corewishlib.messaging.redis import fetch_hash_data, scan_hashes

# Fetch specific hash
data = await fetch_hash_data(redis_client, "user:123")

# Scan all hashes matching pattern
async for key, data in scan_hashes(redis_client, "user:*"):
    print(f"{key}: {data}")
```

---

### 7. MinIO/S3 Storage

#### Async Service
```python
from corewishlib.storage import MinioService, MinioConfig

config = MinioConfig(
    endpoint="minio:9000",
    access_key="minioadmin",
    secret_key="minioadmin",
    bucket_name="uploads",
    secure=False
)

service = MinioService(config)

# Upload file
await service.upload_file("path/to/file.pdf", "documents/file.pdf")

# Download file
await service.download_file("documents/file.pdf", "local/file.pdf")

# Get presigned URL (60 min expiry)
url = await service.get_presigned_url("documents/file.pdf", expiry=3600)

# List objects
files = await service.list_objects(prefix="documents/")

# Health check
health = await service.health_check()
```

#### Sync Service
```python
from corewishlib.storage import MinioSyncService, MinioSyncSettings

settings = MinioSyncSettings(
    endpoint="minio:9000",
    access_key="minioadmin",
    secret_key="minioadmin"
)

service = MinioSyncService(settings, bucket_name="uploads")
service.upload_file("local.pdf", "remote.pdf")
```

---

### 8. Vector Database (Milvus)

```python
from corewishlib.storage import VectorDBService, VectorDBConfig
import numpy as np

config = VectorDBConfig(
    host="milvus",
    port=19530,
    collection_name="product_embeddings",
    dimension=768,
    extra_fields=[
        {"name": "product_id", "dtype": "VARCHAR", "max_length": 64},
        {"name": "category", "dtype": "VARCHAR", "max_length": 128}
    ]
)

db = VectorDBService(config)

# Insert vectors
vectors = np.random.rand(10, 768)  # 10 embeddings
extra_data = {
    "product_id": ["P001", "P002", ...],
    "category": ["electronics", "books", ...]
}
await db.insert(vectors, extra_data)

# Search
query = np.random.rand(768)
results = await db.search(
    query_vector=query,
    limit=5,
    output_fields=["product_id", "category"],
    filter_expr='category == "electronics"'
)
# [{id: 1, score: 0.95, product_id: "P001", category: "electronics"}, ...]

# Query by filter
products = await db.query('category == "books"', limit=10)

# Delete
await db.delete_by_expr('category == "outdated"')
```

---

### 9. FastAPI Middlewares

#### Apply All Middlewares at Once
```python
from fastapi import FastAPI
from corewishlib.middlewares import MiddlewareStack

app = FastAPI()

MiddlewareStack.apply(
    app,
    # Health check
    health=True,
    health_path="/health",
    service_name="my-api",
    service_version="1.0.0",
    # Logging
    logging=True,
    log_excluded_paths=["/health", "/metrics"],
    # Exception handler
    exception_handler=True,
    debug=False,
    # CORS
    cors=True,
    cors_origins=["https://example.com"],
    cors_allow_credentials=True,
    # Auth
    auth=True,
    auth_keys=["secret-key-1", "secret-key-2"],
    auth_exempt=["/docs", "/health"],
    # Rate limiting
    rate_limit=True,
    rate_limit_rpm=120,
    # Compression
    compression=True,
    compression_min_size=1024
)
```

#### Use Individual Middlewares
```python
from corewishlib.middlewares import (
    AuthMiddleware,
    LoggingMiddleware,
    ExceptionHandlerMiddleware
)

app.add_middleware(ExceptionHandlerMiddleware, debug=False)
app.add_middleware(LoggingMiddleware)
app.add_middleware(AuthMiddleware, api_keys=["my-secret-key"])
```

---

### 10. Resilience Patterns

#### Retry with Exponential Backoff
```python
from corewishlib.resilience import retry_with_backoff

@retry_with_backoff(max_retries=5, base_delay=1.0, max_delay=60.0)
async def fetch_data():
    response = await http_client.get("https://api.example.com/data")
    return response.json()
```

#### Circuit Breaker
```python
from corewishlib.resilience import CircuitBreaker

def create_connection():
    return connect_to_service()

def check_health(conn):
    return conn.ping()

breaker = CircuitBreaker(
    factory=create_connection,
    health_check=check_health,
    check_interval=30.0,
    failure_threshold=3
)

# Get connection (auto-reconnects if unhealthy)
conn = breaker.get_connection()
```

#### Retry Queue (for failed operations)
```python
from corewishlib.resilience import RetryQueue, FailedMessage

queue = RetryQueue()

try:
    send_notification(user_id, message)
except Exception as e:
    queue.add(FailedMessage(
        operation="send_notification",
        data={"user_id": user_id, "message": message},
        error=str(e)
    ))

# Process retry queue
def retry_handler(msg: FailedMessage):
    send_notification(msg.data["user_id"], msg.data["message"])

queue.start(retry_handler, interval=60.0)
```

---

### 11. Service Discovery (Consul)

```python
from corewishlib.discovery import ConsulService

consul = ConsulService(host="consul", port=8500)

# Get healthy service addresses
addresses = consul.get_service_addresses("my-api", passing=True)
# ["10.0.1.5:8080", "10.0.1.6:8080"]

# Get random instance
addr = consul.get_random_address("my-api")

# KV store
consul.kv_put("config/feature-flag", "enabled")
value = consul.kv_get("config/feature-flag")

# Register service
consul.register_service(
    name="my-api",
    service_id="my-api-node-1",
    address="10.0.1.10",
    port=8080,
    check={"http": "http://10.0.1.10:8080/health", "interval": "10s"}
)
```

---

### 12. Encryption

```python
from corewishlib.crypto import AESCipher

cipher = AESCipher(key="my-secret-key-32-chars-long!!!!!")

encrypted = cipher.encrypt("sensitive data")
# "base64-encoded-ciphertext..."

decrypted = cipher.decrypt(encrypted)
# "sensitive data"
```

---

### 13. Process Management

```python
from corewishlib.process import ProcessManager

manager = ProcessManager()

def worker_func(name: str):
    while not manager.shutdown_event.is_set():
        print(f"Worker {name} running...")
        time.sleep(1)

# Start workers
manager.start_process("worker-1", target=worker_func, args=("worker-1",))
manager.start_process("worker-2", target=worker_func, args=("worker-2",))

# Check status
print(manager.status())
# {"worker-1": {"pid": 1234, "alive": True, ...}}

# Graceful shutdown
manager.shutdown_all(timeout=10.0)
```

---

### 14. Health Tracking

```python
from corewishlib.process import HealthTracker

tracker = HealthTracker()

tracker.set_healthy("database")
tracker.set_unhealthy("redis", "Connection timeout")
tracker.set_initializing("rabbitmq")

# Check overall health
is_healthy = tracker.is_healthy()  # False (redis is unhealthy)

# Get summary
summary = tracker.summary()
# {
#   "overall": "unhealthy",
#   "components": {
#     "database": {"status": "healthy", "message": None},
#     "redis": {"status": "unhealthy", "message": "Connection timeout"},
#     "rabbitmq": {"status": "initializing", "message": None}
#   }
# }
```

---

### 15. Profiling

```python
from corewishlib.profiler import profile_function, SimpleProfiler

@profile_function(track_memory=True)
def expensive_operation():
    data = [i**2 for i in range(1000000)]
    return sum(data)

# Logs: [profiler] expensive_operation: 125.43ms, peak_mem=76543.2KB

# Context manager
with SimpleProfiler("data_processing"):
    process_large_dataset()
# Logs: [profiler] data_processing: 3421.12ms
```

---

### 16. Auto-Routing

```python
from fastapi import FastAPI
from corewishlib.routing import register_routes, register_websockets

app = FastAPI()

# Auto-discover and register all routers in myapp.api.routes
register_routes(app, "myapp.api.routes", prefix="/api/v1")

# Auto-discover and register WebSocket endpoints
register_websockets(app, "myapp.api.websockets")
```

**Example route module (`myapp/api/routes/users.py`):**
```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/users")
def list_users():
    return {"users": []}
```

---

### 17. Coordinator (Service Orchestration)

```python
from corewishlib.coordinator import BaseCoordinator
from loguru import logger

class MyServiceCoordinator(BaseCoordinator):
    async def initialize(self):
        # Set up connections, consumers, etc.
        self.db = await connect_database()
        self.consumer = await setup_consumer()
        logger.info("Initialized")
    
    async def run(self):
        # Main loop
        while self.running:
            messages = await self.consumer.fetch()
            for msg in messages:
                await self.process(msg)
    
    async def cleanup(self):
        await self.db.close()
        await self.consumer.close()
        logger.info("Cleanup complete")

# Runs until SIGINT/SIGTERM
coordinator = MyServiceCoordinator()
coordinator.start()
```

---

### 18. DTOs

#### Event DTO
```python
from corewishlib.dto import BaseEvent

event = BaseEvent(
    event_type="user.created",
    source="user-service",
    payload={"user_id": "123", "email": "john@example.com"}
)

data = event.to_dict()
```

#### MassTransit Message
```python
from corewishlib.dto import MassTransitMessage

msg = MassTransitMessage.create(
    message={"user_id": "123", "action": "created"},
    message_types=["urn:message:MyApp:UserCreated"],
    source="user-service",
    destination="notification-service"
)

envelope = msg.to_dict()
# Publish to RabbitMQ in MassTransit format
```

---

### 19. Helpers

```python
from corewishlib.helpers import (
    # Async
    run_async, create_task,
    # File
    ensure_directory, cleanup_old_files,
    # Web
    download_file, download_files,
    # Type conversion
    str_to_float, str_to_bool, str_to_int, safe_get,
    # Collections
    split_dict, chunk_list, key_value_list_to_dict,
    # Network
    get_local_ip, get_hostname, extract_ip_from_url, get_mac_address,
    # Signals
    define_signal_handlers,
    # FPS
    FPSCounter
)

# Run async function from sync code
result = run_async(async_function())

# Download files
download_file("https://example.com/file.pdf", "downloads/file.pdf")

# Type conversion
price = str_to_float("1.234,56", locale_decimal=",")  # 1234.56
enabled = str_to_bool("yes")  # True

# Collections
chunks = chunk_list([1, 2, 3, 4, 5], chunk_size=2)  # [[1,2], [3,4], [5]]

# Network
ip = get_local_ip()
hostname = get_hostname()

# Graceful shutdown
define_signal_handlers(shutdown_callback)

# FPS tracking
fps = FPSCounter(window_size=100)
for frame in video:
    process_frame(frame)
    fps.tick()  # Logs average FPS every 100 frames
```

---

## 🏗️ Module Overview

| Module | Purpose |
|--------|---------|
| `config` | JSON settings with fallback |
| `logging` | File + OpenSearch logging |
| `exceptions` | HTTP exception hierarchy |
| `enums` | Status codes, component health |
| `responses` | Pydantic response models |
| `database` | SQLAlchemy ORM + repository |
| `messaging.rabbitmq` | RabbitMQ consumer/publisher |
| `messaging.redis` | Redis Sentinel, Pub/Sub, data access |
| `storage` | MinIO/S3 + Milvus vector DB |
| `middlewares` | 7 FastAPI middlewares + stack helper |
| `resilience` | Backoff, circuit breaker, retry queue |
| `crypto` | AES encryption |
| `deduplication` | Time-window notification dedup |
| `discovery` | Consul service discovery + KV |
| `process` | Multiprocess manager + health tracker |
| `profiler` | Function/request timing |
| `routing` | Auto-register FastAPI routes |
| `coordinator` | Service lifecycle orchestration |
| `dto` | Event/response/MassTransit DTOs |
| `helpers` | Async, file, web, type, network utils |
| `utils` | UTC datetime helpers |

---

## 📋 Requirements

- **Python**: 3.9+
- **Core dependencies**: `loguru`, `requests`
- **Optional dependencies**: See installation extras above

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 🤝 Contributing

Contributions are welcome! Please open an issue or submit a pull request.

---

## 📞 Support

For issues, questions, or feature requests, please open an issue on GitHub.

---

**Built with ❤️ for microservices development**
