# Quickstart: Foundational Infrastructure

**Feature**: 001-foundational-infrastructure
**Date**: 2026-02-05

## Prerequisites

- Python 3.11+
- PostgreSQL database (Neon or Supabase recommended)
- Cloudflare R2 bucket with API credentials
- Git

## Quick Setup

### 1. Clone and Setup Environment

```bash
# Clone repository
git clone <repository-url>
cd course-companion-FTE

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Unix/Mac)
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
pip install -r backend/requirements-dev.txt
```

### 2. Configure Environment Variables

```bash
# Copy example environment file
cp backend/.env.example backend/.env

# Edit with your values
```

**Required Environment Variables**:

```env
# Application
ENVIRONMENT=development
DEBUG=true
APP_VERSION=0.1.0

# Database (Neon/Supabase PostgreSQL)
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/database

# Cloudflare R2 Storage
R2_ACCOUNT_ID=your_account_id
R2_ACCESS_KEY_ID=your_access_key
R2_SECRET_ACCESS_KEY=your_secret_key
R2_BUCKET_NAME=course-content

# CORS (comma-separated origins)
CORS_ORIGINS=http://localhost:3000,https://chat.openai.com
```

### 3. Initialize Database

```bash
cd backend

# Run migrations
alembic upgrade head
```

### 4. Start Development Server

```bash
# From backend directory
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# Expected response:
{
  "status": "healthy",
  "timestamp": "2026-02-05T10:00:00Z",
  "version": "0.1.0",
  "components": {
    "database": {"status": "healthy", "latency_ms": 5.2},
    "storage": {"status": "healthy", "latency_ms": 120.5}
  }
}

# API Documentation
# Open in browser: http://localhost:8000/docs
```

---

## Development Workflow

### Running Tests (TDD)

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html --cov-fail-under=80

# Run specific test types
pytest tests/unit/
pytest tests/integration/
pytest tests/contract/

# Watch mode (requires pytest-watch)
ptw
```

### Database Migrations

```bash
cd backend

# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# View migration history
alembic history
```

### Code Quality

```bash
# Format code
black src/ tests/

# Lint
ruff check src/ tests/

# Type check
mypy src/
```

---

## Project Structure

```
backend/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI app
│   ├── config.py            # Settings
│   ├── database.py          # DB connection
│   ├── storage.py           # R2 client
│   ├── api/
│   │   ├── router.py
│   │   └── health.py
│   ├── models/
│   │   ├── base.py
│   │   ├── user.py
│   │   ├── course.py
│   │   ├── chapter.py
│   │   └── quiz.py
│   └── schemas/
│       ├── health.py
│       └── common.py
├── tests/
│   ├── conftest.py
│   ├── contract/
│   ├── integration/
│   └── unit/
├── alembic/
├── .env.example
├── requirements.txt
└── requirements-dev.txt
```

---

## Environment Setup by Platform

### Neon PostgreSQL

1. Create project at [neon.tech](https://neon.tech)
2. Copy connection string from dashboard
3. Replace `postgresql://` with `postgresql+asyncpg://` for async driver

### Supabase PostgreSQL

1. Create project at [supabase.com](https://supabase.com)
2. Go to Project Settings → Database
3. Copy connection string (use "Connection pooling" for production)
4. Replace `postgresql://` with `postgresql+asyncpg://`

### Cloudflare R2

1. Go to Cloudflare Dashboard → R2
2. Create bucket (e.g., `course-content`)
3. Create API token with read/write access
4. Note Account ID, Access Key ID, Secret Access Key

---

## Common Issues

### Database Connection Failed

**Error**: `asyncpg.exceptions.InvalidPasswordError`

**Solution**: Verify DATABASE_URL format:
```
postgresql+asyncpg://user:password@host:5432/database
```

### R2 Access Denied

**Error**: `botocore.exceptions.ClientError: AccessDenied`

**Solution**:
1. Verify R2 credentials are correct
2. Check API token has read/write permissions
3. Verify bucket name matches R2_BUCKET_NAME

### CORS Errors

**Error**: `Access-Control-Allow-Origin` header missing

**Solution**:
1. Add your frontend origin to CORS_ORIGINS
2. Restart the server
3. Verify origin includes protocol (http:// or https://)

---

## Next Steps

1. Run `/sp.tasks` to generate implementation tasks
2. Follow TDD workflow: RED → GREEN → REFACTOR
3. Verify 80%+ test coverage before completion
