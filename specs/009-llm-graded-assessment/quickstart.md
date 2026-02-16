# Quickstart: LLM-Graded Assessment

**Feature**: 009-llm-graded-assessment | **Date**: 2026-02-13

## Prerequisites

- Backend running with Phase 1 features operational
- 008-adaptive-learning-path premium infrastructure in place (premium router, llm_service.py)
- Anthropic API key configured in `.env` as `ANTHROPIC_API_KEY`
- PostgreSQL database with existing schema (users, quizzes, etc.)

## Implementation Order

### Step 1: Database Migration

Create `assessment_logs` table:

```bash
cd backend
alembic revision --autogenerate -m "009_create_assessment_logs"
alembic upgrade head
```

### Step 2: New Files to Create

```text
backend/src/
├── models/
│   └── assessment_log.py          # NEW: AssessmentLog SQLAlchemy model
├── schemas/
│   └── assessment.py              # NEW: Request/response Pydantic schemas
├── services/
│   └── assessment_service.py      # NEW: Grading orchestration + rate limiting
└── api/
    └── premium/
        └── assess.py              # NEW: POST /premium/assess endpoint

backend/tests/
├── contract/
│   └── test_assessment_contracts.py   # NEW: Schema validation tests
├── integration/
│   └── test_assessment_api.py         # NEW: Full endpoint tests
└── unit/
    └── test_assessment_service.py     # NEW: Service logic tests
```

### Step 3: Files to Modify

```text
backend/src/
├── api/premium/router.py          # ADD: Include assess router
└── models/__init__.py             # ADD: Export AssessmentLog (if applicable)
```

### Step 4: Key Dependencies

Add to `requirements.txt` (if not already present from 008):
```
anthropic>=0.18.0
```

### Step 5: Environment Variables

Add to `.env`:
```
ANTHROPIC_API_KEY=sk-ant-...
```

## TDD Execution Order

Following Red-Green-Refactor per CLAUDE.md:

1. **Contract tests** — Validate request/response schemas against OpenAPI contract
2. **Integration tests** — Test full endpoint with mocked LLM
3. **Unit tests** — Test assessment_service logic (rate limiting, grading, fallback)
4. **Implementation** — Make all tests pass
5. **Coverage check** — Verify ≥ 80%

## Key Test Scenarios

| # | Scenario | Expected | Test Type |
|---|----------|----------|-----------|
| 1 | Pro user submits valid assessment | 200 + graded result | Integration |
| 2 | Free user submits assessment | 403 INSUFFICIENT_TIER | Integration |
| 3 | Premium user submits assessment | 403 INSUFFICIENT_TIER | Integration |
| 4 | Team user submits assessment | 200 + graded result | Integration |
| 5 | Pro user at daily limit (10) | 429 RATE_LIMIT_EXCEEDED | Integration |
| 6 | Team user at daily limit (20) | 429 RATE_LIMIT_EXCEEDED | Integration |
| 7 | Empty answer | 422 VALIDATION_ERROR | Contract |
| 8 | Answer > 4000 chars | 422 VALIDATION_ERROR | Contract |
| 9 | max_points = 0 | 422 VALIDATION_ERROR | Contract |
| 10 | max_points = 101 | 422 VALIDATION_ERROR | Contract |
| 11 | LLM timeout (>30s) | 200 + fallback result | Integration |
| 12 | LLM returns malformed JSON | 200 + fallback result | Unit |
| 13 | Assessment logged with cost | Log entry created | Unit |
| 14 | Fallback: no cost logged | estimated_cost = 0 | Unit |
| 15 | remaining_assessments in response | Correct count | Integration |

## Quick Verification

```bash
# Run all assessment tests
pytest tests/ -k "assessment" -v

# Run with coverage
pytest tests/ -k "assessment" --cov=src --cov-report=term-missing

# Run contract tests only
pytest tests/contract/test_assessment_contracts.py -v

# Run integration tests only
pytest tests/integration/test_assessment_api.py -v
```
