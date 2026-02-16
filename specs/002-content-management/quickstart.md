# Quickstart: Content Management System

**Feature**: 002-content-management
**Date**: 2026-02-05
**Prerequisites**: 001-foundational-infrastructure completed

## Overview

This guide walks through setting up and testing the Content Management System APIs. By the end, you'll have working endpoints for courses and chapters with premium content gating.

## Prerequisites

Ensure foundational infrastructure is running:

```bash
# From backend directory
cd backend

# Verify environment
cat .env | grep -E "(DATABASE|R2)"
# Should show DATABASE_URL and R2_* variables

# Run migrations
alembic upgrade head

# Start server
uvicorn src.main:app --reload
```

## API Endpoints

### 1. List All Courses

```bash
# Get all published courses
curl http://localhost:8000/courses

# Response
{
  "courses": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "Python Fundamentals",
      "description": "Learn Python from scratch",
      "slug": "python-fundamentals",
      "thumbnail_url": "https://r2.example.com/thumbnails/python.png",
      "chapter_count": 12,
      "total_duration_minutes": 180,
      "free_chapter_count": 3
    }
  ],
  "pagination": {
    "offset": 0,
    "limit": 20,
    "total": 1,
    "has_more": false
  }
}
```

### 2. Get Course Details

```bash
# Get single course with chapter previews
curl http://localhost:8000/courses/550e8400-e29b-41d4-a716-446655440000

# Response
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Python Fundamentals",
  "description": "Learn Python from scratch",
  "slug": "python-fundamentals",
  "thumbnail_url": "https://r2.example.com/thumbnails/python.png",
  "chapter_count": 12,
  "total_duration_minutes": 180,
  "free_chapter_count": 3,
  "is_published": true,
  "created_at": "2026-02-01T10:00:00Z",
  "updated_at": "2026-02-04T15:30:00Z",
  "chapters": [
    {
      "id": "chapter-uuid-1",
      "title": "Introduction to Python",
      "order": 1,
      "estimated_minutes": 15,
      "is_premium": false
    },
    {
      "id": "chapter-uuid-2",
      "title": "Variables and Data Types",
      "order": 2,
      "estimated_minutes": 20,
      "is_premium": false
    }
  ]
}
```

### 3. List Course Chapters

```bash
# Get ordered chapter list for a course
curl http://localhost:8000/courses/550e8400-e29b-41d4-a716-446655440000/chapters

# Response
{
  "course_id": "550e8400-e29b-41d4-a716-446655440000",
  "course_title": "Python Fundamentals",
  "chapters": [
    {
      "id": "chapter-uuid-1",
      "title": "Introduction to Python",
      "order": 1,
      "estimated_minutes": 15,
      "is_premium": false,
      "current_version": 2
    }
  ]
}
```

### 4. Get Chapter Content

```bash
# Get chapter content (free chapter - no auth needed)
curl http://localhost:8000/chapters/chapter-uuid-1

# Response
{
  "id": "chapter-uuid-1",
  "title": "Introduction to Python",
  "content": "# Introduction to Python\n\nPython is a versatile...",
  "content_type": "text/markdown",
  "order": 1,
  "estimated_minutes": 15,
  "is_premium": false,
  "version": 2
}
```

### 5. Get Specific Content Version

```bash
# Get version 1 of the chapter
curl "http://localhost:8000/chapters/chapter-uuid-1?version=1"

# Response
{
  "id": "chapter-uuid-1",
  "title": "Introduction to Python",
  "content": "# Introduction to Python\n\nOriginal content...",
  "content_type": "text/markdown",
  "order": 1,
  "estimated_minutes": 15,
  "is_premium": false,
  "version": 1
}
```

## Premium Content Gating

### Free User Accessing Premium Content

```bash
# Attempt to access premium chapter without subscription
curl http://localhost:8000/chapters/chapter-uuid-4 \
  -H "Authorization: Bearer free_user_token"

# Response: 403 Forbidden
{
  "detail": {
    "error": "premium_required",
    "message": "This chapter requires a premium subscription",
    "chapter_id": "chapter-uuid-4",
    "required_tier": "premium"
  }
}
```

### Premium User Accessing Content

```bash
# Premium user can access all content
curl http://localhost:8000/chapters/chapter-uuid-4 \
  -H "Authorization: Bearer premium_user_token"

# Response: 200 OK with content
{
  "id": "chapter-uuid-4",
  "title": "Advanced Functions",
  "content": "# Advanced Functions\n\nPremium content...",
  ...
}
```

## Error Responses

### 404 Not Found

```bash
curl http://localhost:8000/courses/nonexistent-id

# Response
{
  "detail": {
    "error": "not_found",
    "message": "Course not found",
    "details": {
      "course_id": "nonexistent-id"
    }
  }
}
```

### 503 Service Unavailable (R2 Down)

```bash
# When R2 is temporarily unavailable
{
  "detail": {
    "error": "service_unavailable",
    "message": "Content storage temporarily unavailable",
    "details": {
      "retry_after": 30
    }
  }
}
# Response headers include: Retry-After: 30
```

## Testing with pytest

```bash
# Run all content management tests
pytest tests/integration/test_courses_api.py -v
pytest tests/integration/test_chapters_api.py -v

# Run with coverage
pytest tests/ --cov=src/api --cov=src/services --cov-report=html

# Run contract tests
pytest tests/contract/test_courses_contract.py -v
pytest tests/contract/test_chapters_contract.py -v
```

## Sample Test Data Setup

Create test content in R2:

```bash
# Using AWS CLI with R2 endpoint
aws s3 cp test-content/chapter-1.md \
  s3://course-content/courses/python-fundamentals/chapters/01_v1.md \
  --endpoint-url https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com

# Or via Python script
python scripts/seed_content.py
```

## Environment Variables

Required in `.env`:

```bash
# Database (from 001)
DATABASE_URL=postgresql+asyncpg://user:pass@host/db

# R2 Storage (from 001)
R2_ACCOUNT_ID=your_account_id
R2_ACCESS_KEY_ID=your_access_key
R2_SECRET_ACCESS_KEY=your_secret_key
R2_BUCKET_NAME=course-content

# Content Settings (new for 002)
CONTENT_STREAMING_THRESHOLD_KB=500
```

## Performance Verification

```bash
# Verify course list performance
curl -w "\nTime: %{time_total}s\n" http://localhost:8000/courses
# Should be < 0.5s (SC-001)

# Verify chapter content performance
curl -w "\nTime: %{time_total}s\n" http://localhost:8000/chapters/chapter-uuid-1
# Should be < 0.3s for content < 500KB (SC-002)
```

## Next Steps

After completing content management setup:

1. Proceed to `003-chapter-navigation` for next/previous chapter logic
2. Integrate with `004-rule-based-quiz` for chapter assessments
3. Connect to `005-progress-tracking` for completion tracking

## Troubleshooting

### R2 Connection Issues

```bash
# Test R2 connectivity
python -c "
from src.storage import create_r2_client
from src.config import settings
client = create_r2_client(settings.r2)
print(client.list_buckets())
"
```

### Database Migration Issues

```bash
# Check current migration state
alembic current

# Force upgrade if stuck
alembic upgrade head --sql  # Preview SQL
alembic upgrade head        # Apply
```

### Content Not Found

```bash
# Verify content exists in R2
aws s3 ls s3://course-content/courses/ \
  --endpoint-url https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com \
  --recursive
```
