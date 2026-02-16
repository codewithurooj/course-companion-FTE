# Research: Foundational Infrastructure

**Feature**: 001-foundational-infrastructure
**Date**: 2026-02-05
**Status**: Complete

## Research Questions

### RQ-001: FastAPI Async Database Integration

**Question**: How to integrate async PostgreSQL with FastAPI using SQLAlchemy 2.0?

**Decision**: Use SQLAlchemy 2.0 async engine with asyncpg driver and async session factory.

**Rationale**:
- SQLAlchemy 2.0 has first-class async support via `create_async_engine`
- asyncpg is the fastest PostgreSQL driver for Python async
- Dependency injection via FastAPI's `Depends()` for session management

**Implementation Pattern**:
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

engine = create_async_engine(
    "postgresql+asyncpg://user:pass@host/db",
    pool_size=10,
    max_overflow=20
)

async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
```

**Alternatives Considered**:
- SQLModel: Less mature async, limited to simple use cases
- encode/databases: Lighter but less feature-rich than SQLAlchemy
- Raw asyncpg: No ORM benefits, manual SQL

---

### RQ-002: Pydantic Settings Configuration Pattern

**Question**: How to structure environment configuration with validation and defaults?

**Decision**: Use `pydantic-settings` BaseSettings with nested configuration groups.

**Rationale**:
- Type coercion from environment strings to Python types
- Validation errors surface immediately at startup
- Support for `.env` files in development
- Easy to test by passing values directly

**Implementation Pattern**:
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DB_")

    host: str
    port: int = 5432
    user: str
    password: str
    name: str
    pool_size: int = 10

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    environment: str = "development"
    debug: bool = False
    database: DatabaseSettings = DatabaseSettings()
```

**Alternatives Considered**:
- dynaconf: More complex, overkill for this use case
- python-decouple: No type validation
- Manual os.environ: Error-prone, no validation

---

### RQ-003: Cloudflare R2 Integration via boto3

**Question**: How to configure boto3 for Cloudflare R2 S3-compatible storage?

**Decision**: Use boto3 with custom endpoint_url and explicit credentials.

**Rationale**:
- R2 implements S3 API; boto3 is the standard Python SDK
- Requires only endpoint_url override
- Existing S3 code patterns transfer directly

**Implementation Pattern**:
```python
import boto3
from botocore.config import Config

def create_r2_client(
    account_id: str,
    access_key_id: str,
    secret_access_key: str
) -> boto3.client:
    return boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        config=Config(
            signature_version="s3v4",
            retries={"max_attempts": 3}
        )
    )
```

**Environment Variables**:
```
R2_ACCOUNT_ID=your_account_id
R2_ACCESS_KEY_ID=your_access_key
R2_SECRET_ACCESS_KEY=your_secret_key
R2_BUCKET_NAME=course-content
```

**Alternatives Considered**:
- aiobotocore: Async but adds complexity without clear benefit
- Direct HTTP with requests: Reinvents S3 authentication
- Cloudflare Workers: Overkill for simple storage access

---

### RQ-004: Health Check Best Practices

**Question**: What should a production health check endpoint include?

**Decision**: Implement comprehensive health check with component status.

**Rationale**:
- Kubernetes/container orchestrators require health endpoints
- Component-level status aids debugging
- Should be fast but thorough enough to catch issues

**Implementation Pattern**:
```python
from pydantic import BaseModel
from datetime import datetime
from enum import Enum

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

class ComponentHealth(BaseModel):
    status: HealthStatus
    latency_ms: float | None = None
    message: str | None = None

class HealthResponse(BaseModel):
    status: HealthStatus
    timestamp: datetime
    version: str
    components: dict[str, ComponentHealth]
```

**Health Check Components**:
1. **Database**: Execute `SELECT 1` with timeout
2. **Storage (R2)**: HEAD request on bucket
3. **Self**: Always healthy if responding

**Performance Target**: < 500ms total (SC-001)

---

### RQ-005: CORS Configuration for ChatGPT App

**Question**: How to configure CORS for ChatGPT App integration?

**Decision**: Use FastAPI CORSMiddleware with configurable allowed origins.

**Rationale**:
- ChatGPT App makes cross-origin requests to backend
- Origins should be configurable per environment
- Preflight (OPTIONS) must be fast

**Implementation Pattern**:
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,  # From env: comma-separated list
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
```

**Environment Variable**:
```
CORS_ORIGINS=https://chat.openai.com,https://chatgpt.com
```

**Security Note**: Never use `allow_origins=["*"]` in production.

---

### RQ-006: Alembic Async Migration Setup

**Question**: How to configure Alembic for async SQLAlchemy?

**Decision**: Use Alembic with async-compatible `env.py` configuration.

**Rationale**:
- Alembic needs special setup for async engines
- Use `run_async()` wrapper in env.py
- Keep migration scripts synchronous

**Implementation Pattern** (alembic/env.py):
```python
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context

def run_async(coroutine):
    asyncio.get_event_loop().run_until_complete(coroutine)

async def run_migrations_online():
    engine = create_async_engine(config.database_url)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)

run_async(run_migrations_online())
```

---

## Dependency Versions

Based on research, recommended versions:

```
# requirements.txt
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
sqlalchemy>=2.0.25
asyncpg>=0.29.0
pydantic>=2.6.0
pydantic-settings>=2.1.0
boto3>=1.34.0
alembic>=1.13.0
python-multipart>=0.0.6

# requirements-dev.txt
pytest>=8.0.0
pytest-asyncio>=0.23.0
pytest-cov>=4.1.0
httpx>=0.26.0
factory-boy>=3.3.0
```

---

## Key Findings Summary

| Topic | Decision | Confidence |
|-------|----------|------------|
| Database Driver | asyncpg with SQLAlchemy 2.0 async | High |
| Configuration | pydantic-settings BaseSettings | High |
| Storage SDK | boto3 with R2 endpoint | High |
| Health Check | Component-level with timeout | High |
| CORS | FastAPI CORSMiddleware | High |
| Migrations | Alembic with async wrapper | High |

All research questions resolved. Ready for Phase 1 design.
