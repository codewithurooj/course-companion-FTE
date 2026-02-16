# Data Model: LLM-Graded Assessment

**Feature**: 009-llm-graded-assessment
**Date**: 2026-02-13
**Status**: Draft

## Entity Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                    LLM-Graded Assessment Data Model                  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│   ┌──────────┐         ┌─────────────────┐                          │
│   │   User   │ 1───N   │ AssessmentLog   │                          │
│   │ (existing)│────────►│   (NEW)         │                          │
│   └──────────┘         └─────────────────┘                          │
│        │                                                             │
│        │  subscription_tier: PRO | TEAM                              │
│        │  (gate for /premium/assess)                                 │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

## New Entity: AssessmentLog

Tracks every LLM assessment attempt for cost tracking, rate limiting, and audit purposes.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `user_id` | UUID | FK (users.id), Not Null, Index | Submitting user |
| `question_hash` | String(64) | Not Null | SHA-256 hash of question text (analytics without PII) |
| `input_tokens` | Integer | Not Null, Default: 0 | Tokens sent to LLM |
| `output_tokens` | Integer | Not Null, Default: 0 | Tokens received from LLM |
| `total_tokens` | Integer | Not Null, Default: 0 | Sum of input + output tokens |
| `estimated_cost` | Numeric(10,6) | Not Null, Default: 0 | Cost in USD |
| `model_used` | String(50) | Not Null, Default: 'claude-sonnet' | LLM model identifier |
| `evaluation_method` | String(30) | Not Null | 'llm' or 'rule-based-fallback' |
| `score` | Integer | Nullable | Score awarded (null if fallback without scoring) |
| `max_points` | Integer | Not Null | Maximum possible score |
| `created_at` | DateTime(tz) | Auto-gen, Index | Timestamp (used for rate limiting) |
| `updated_at` | DateTime(tz) | Auto-update | Last modification |

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, Numeric, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

class AssessmentLog(Base):
    __tablename__ = "assessment_logs"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    question_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False
    )
    input_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )
    output_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0
    )
    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 6),
        nullable=False,
        default=0
    )
    model_used: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="claude-sonnet"
    )
    evaluation_method: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )
    score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )
    max_points: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship()

    # Indexes for rate limiting queries
    __table_args__ = (
        Index(
            "ix_assessment_logs_user_date",
            "user_id",
            "created_at",
            postgresql_using="btree"
        ),
    )
```

### Validation Rules

- `user_id`: Must reference existing user with Pro or Team tier
- `question_hash`: Exactly 64 hex characters (SHA-256)
- `input_tokens`, `output_tokens`, `total_tokens`: Non-negative integers
- `estimated_cost`: Non-negative decimal, max 6 decimal places
- `evaluation_method`: Must be one of: "llm", "rule-based-fallback"
- `score`: 0 to max_points (when not null)
- `max_points`: 1 to 100

### Key Queries

**Daily rate limit check** (used before each assessment):
```sql
SELECT COUNT(*)
FROM assessment_logs
WHERE user_id = :user_id
  AND created_at >= DATE_TRUNC('day', NOW() AT TIME ZONE 'UTC')
  AND created_at < DATE_TRUNC('day', NOW() AT TIME ZONE 'UTC') + INTERVAL '1 day';
```

**Cost summary for a user** (admin/reporting):
```sql
SELECT
    COUNT(*) as total_assessments,
    SUM(estimated_cost) as total_cost,
    SUM(total_tokens) as total_tokens
FROM assessment_logs
WHERE user_id = :user_id
  AND created_at >= :start_date
  AND created_at < :end_date;
```

## Indexes

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| assessment_logs | ix_assessment_logs_user_id | user_id | BTREE | User lookup |
| assessment_logs | ix_assessment_logs_user_date | (user_id, created_at) | BTREE | Daily rate limit query |

## Migration Strategy

### Migration: 009_assessment_logs

```sql
-- 009_create_assessment_logs.sql (Alembic generated)

CREATE TABLE assessment_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_hash VARCHAR(64) NOT NULL,
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    total_tokens INTEGER NOT NULL DEFAULT 0,
    estimated_cost NUMERIC(10,6) NOT NULL DEFAULT 0,
    model_used VARCHAR(50) NOT NULL DEFAULT 'claude-sonnet',
    evaluation_method VARCHAR(30) NOT NULL,
    score INTEGER,
    max_points INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX ix_assessment_logs_user_id ON assessment_logs(user_id);
CREATE INDEX ix_assessment_logs_user_date ON assessment_logs(user_id, created_at);
```

**Rollback**: `DROP TABLE assessment_logs;`

## Pydantic Schemas (API Layer)

```python
# schemas/assessment.py

from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime

class AssessmentRequest(BaseModel):
    """Request body for POST /premium/assess"""
    question: str = Field(..., min_length=1, max_length=2000)
    student_answer: str = Field(..., min_length=1, max_length=4000)
    rubric: str = Field(..., min_length=1, max_length=2000)
    max_points: int = Field(..., ge=1, le=100)

class AssessmentResult(BaseModel):
    """Response body for POST /premium/assess"""
    score: int = Field(..., ge=0)
    feedback: str
    strengths: list[str]
    areas_to_improve: list[str]
    model_answer: str
    remaining_assessments: int = Field(..., ge=0)
    evaluation_method: str = Field(..., pattern="^(llm|rule-based-fallback)$")

class AssessmentLogResponse(BaseModel):
    """Admin view of assessment log entry"""
    id: UUID
    user_id: UUID
    question_hash: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost: float
    model_used: str
    evaluation_method: str
    score: int | None
    max_points: int
    created_at: datetime

    class Config:
        from_attributes = True
```

## Entity Relationships Summary

| Relationship | Type | Cascade | Description |
|--------------|------|---------|-------------|
| User → AssessmentLog | 1:N | DELETE | User has many assessment logs |

## No Changes to Existing Models

This feature does **not** modify any existing Phase 1 models:
- User model: No changes (subscription_tier already has PRO/TEAM)
- Quiz model: No changes (Phase 1 rule-based grading untouched)
- QuizAttempt model: No changes
- Progress model: No changes
