# Data Model: Adaptive Learning Path

**Feature**: 008-adaptive-learning-path | **Date**: 2026-02-13

## New Entities

### UsageRecord

Logs every AI/LLM invocation for cost tracking and auditing (FR-009).

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK, auto-generated | Inherited from Base |
| user_id | UUID | FK → users.id, NOT NULL, indexed | User who triggered the AI call |
| feature | String(50) | NOT NULL | Feature name (e.g., "adaptive_path") |
| input_tokens | Integer | NOT NULL, >= 0 | Tokens sent to LLM |
| output_tokens | Integer | NOT NULL, >= 0 | Tokens received from LLM |
| cost_usd | Numeric(10,6) | NOT NULL, >= 0 | Calculated cost in USD |
| model_id | String(100) | NOT NULL | LLM model identifier used |
| request_metadata | JSONB | nullable | Optional metadata (prompt hash, etc.) |
| created_at | DateTime(tz) | auto, server_default=now() | Inherited from Base |
| updated_at | DateTime(tz) | auto, server_default=now() | Inherited from Base |

**Indexes**: `(user_id, created_at)` composite for monthly aggregation queries.

**Relationships**: `user` → User (many-to-one)

### CostCeiling

Configurable monthly spending limit per subscription tier (FR-011).

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | UUID | PK, auto-generated | Inherited from Base |
| tier | Enum(SubscriptionTier) | NOT NULL, UNIQUE | Subscription tier this ceiling applies to |
| monthly_limit_usd | Numeric(10,2) | NOT NULL, > 0 | Maximum monthly spend allowed |
| warning_threshold_pct | Integer | NOT NULL, default=80 | Percentage at which to warn user |
| created_at | DateTime(tz) | auto | Inherited from Base |
| updated_at | DateTime(tz) | auto | Inherited from Base |

**Seed Data**:
| Tier | Monthly Limit | Warning Threshold |
|------|--------------|-------------------|
| PRO | $5.00 | 80% |
| TEAM | $20.00 | 80% |

### User Model Extension

Add nullable field to existing `User` model for subscription expiry tracking.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| subscription_expires_at | DateTime(tz) | nullable | When subscription expires; null = perpetual |

## Computed Views (Not Persisted)

### LearningProfile

Aggregated from quiz_attempts + progress. Built on-demand per request.

| Field | Type | Source |
|-------|------|--------|
| user_id | UUID | Parameter |
| quiz_scores | list[QuizScoreEntry] | Aggregate quiz_attempts by quiz_id |
| chapter_progress | list[ChapterProgressEntry] | From progress table |
| total_quizzes_taken | int | COUNT(quiz_attempts) |
| average_score | float | AVG(quiz_attempts.score) |
| struggle_areas | list[str] | Chapters/topics with score < 70% |
| strengths | list[str] | Chapters/topics with score >= 90% |
| time_spent | dict[chapter_id, minutes] | Computed from progress timestamps |

### QuizScoreEntry

| Field | Type | Description |
|-------|------|-------------|
| quiz_id | UUID | Quiz identifier |
| chapter_id | UUID | Associated chapter |
| chapter_title | str | For display |
| best_score | int | Highest score across attempts |
| attempts | int | Number of attempts |
| last_attempt_at | datetime | Most recent attempt |

### ChapterProgressEntry

| Field | Type | Description |
|-------|------|-------------|
| chapter_id | UUID | Chapter identifier |
| chapter_title | str | For display |
| status | ProgressStatus | not_started / in_progress / completed |
| time_spent_minutes | float | Computed from started_at/completed_at/last_accessed |

### UsageSummary

Aggregated from usage_records for current billing cycle.

| Field | Type | Description |
|-------|------|-------------|
| user_id | UUID | User |
| billing_cycle_start | date | Start of current month |
| billing_cycle_end | date | End of current month |
| total_requests | int | COUNT of usage_records |
| total_input_tokens | int | SUM of input_tokens |
| total_output_tokens | int | SUM of output_tokens |
| total_cost_usd | Decimal | SUM of cost_usd |
| monthly_limit_usd | Decimal | From cost_ceilings table |
| remaining_usd | Decimal | limit - total_cost |
| usage_percentage | float | (total_cost / limit) * 100 |

## Entity Relationship Diagram

```
┌──────────┐     ┌──────────────┐     ┌──────────────┐
│   User   │────<│ UsageRecord  │     │ CostCeiling  │
│          │     │              │     │              │
│ tier ────│─────│──────────────│────>│ tier         │
│ expires  │     │ feature      │     │ monthly_limit│
└──────────┘     │ tokens/cost  │     │ warning_pct  │
     │           └──────────────┘     └──────────────┘
     │
     ├────<┌──────────────┐     ┌──────────┐
     │     │ QuizAttempt  │────>│   Quiz   │
     │     │ (existing)   │     │(existing)│
     │     └──────────────┘     └──────────┘
     │
     └────<┌──────────────┐     ┌──────────┐
           │  Progress    │────>│ Chapter  │
           │ (existing)   │     │(existing)│
           └──────────────┘     └──────────┘
```

## State Transitions

### Usage Lifecycle
```
Request Received → Check Tier → Check Ceiling → Execute LLM → Log Usage → Return Response
                       │              │                              │
                       ▼              ▼                              ▼
                   403 Denied    429 Ceiling     UsageRecord created with tokens/cost
                                 Reached
```

### Ceiling States (per user per month)
```
NORMAL (< 80%) → WARNING (80-99%) → BLOCKED (>= 100%) → RESET (new billing cycle)
```

## Validation Rules

- `UsageRecord.cost_usd`: Must be >= 0; calculated as `(input_tokens * input_rate + output_tokens * output_rate)`
- `CostCeiling.monthly_limit_usd`: Must be > 0
- `CostCeiling.warning_threshold_pct`: Must be 1-99
- `User.subscription_expires_at`: If set and in the past, treat user as FREE tier for premium features
- LearningProfile requires `total_quizzes_taken >= 2` for path generation
