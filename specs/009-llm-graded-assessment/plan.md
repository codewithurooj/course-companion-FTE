# Implementation Plan: LLM-Graded Assessment

**Branch**: `009-llm-graded-assessment` | **Date**: 2026-02-13 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/009-llm-graded-assessment/spec.md`

## Summary

Implement the LLM-Graded Assessment endpoint — Course Companion FTE's second Phase 2 hybrid-intelligence feature. The backend exposes `POST /premium/assess` which accepts a free-form student answer, question, rubric, and max_points, then sends a structured prompt to Claude Sonnet for semantic evaluation. The response includes a score, constructive feedback, strengths, areas to improve, and a model answer. The feature is gated to Pro/Team tier subscribers, enforces daily rate limits (10 Pro / 20 Team), tracks per-assessment token usage and cost, and falls back to simplified evaluation on LLM failure. The endpoint lives under the existing `/premium/*` route namespace, fully isolated from Phase 1 deterministic APIs.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, pydantic 2.x, anthropic (Python SDK — shared with 008)
**Storage**: PostgreSQL (Neon/Supabase) — new table: `assessment_logs`
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx, unittest.mock (LLM mocking)
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend only — Phase 2)
**Performance Goals**: Assessment evaluation < 30 seconds p95 (SC-001), cost per assessment ≤ $0.02 (SC-007)
**Constraints**: LLM calls ONLY for Pro/Team tier, user-initiated, cost-tracked; 80%+ test coverage; Phase 1 APIs unaffected
**Scale/Scope**: 10K users, ~5% Pro-tier adoption = ~500 Pro users, avg 2 assessments/day

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ JUSTIFIED | Phase 2 feature — LLM calls justified per Principle II conditions |
| **II. Selective Hybrid** | ✅ PASS | Feature-scoped (`/premium/assess` only), user-initiated (explicit POST), premium-gated (Pro/Team tier, FR-003), cost-tracked (FR-009, assessment_logs), justified (spec: rubric-based semantic evaluation impossible without LLM) |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | All LLM calls mocked in tests; contract → integration → unit order; 80%+ coverage |
| **IV. Dual Frontend** | ✅ PASS | Backend API consumed by ChatGPT App (Phase 2); web frontend deferred (Phase 3) |
| **V. Deterministic Backend** | ✅ ISOLATED | Premium routes in `/premium/*` namespace; Phase 1 `/quizzes/{id}/submit` untouched (FR-011) |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec with 5 user stories, 14 acceptance scenarios, 13 FRs, 7 edge cases |
| **VII. Agent Skills** | ✅ SUPPORTS | ChatGPT quiz-master skill can invoke assessment endpoint for open-ended questions |
| **VIII. Freemium Model** | ✅ PASS | Pro-tier ($19.99/mo) minimum; Team-tier gets 2x daily limit |
| **IX. Cost Efficiency** | ✅ PASS | ~$0.013/assessment, daily rate limits cap spend, per-assessment logging |

**Constitution Check: PASSED** — All Principle II conditions are satisfied.

### Complexity Justification (Principle II Hybrid Violation)

| Condition | Evidence |
|-----------|----------|
| Feature-scoped | Only `POST /premium/assess` triggers LLM |
| User-initiated | Explicit POST request required; no background processing |
| Premium-gated | FR-003: Pro or Team tier verified before LLM call |
| Cost-tracked | FR-009: Every invocation logged with tokens + cost in `assessment_logs` |
| Justified | Rule-based grading cannot evaluate reasoning, explanations, code logic, or creative problem-solving (spec §Business Justification) |

## Project Structure

### Documentation (this feature)

```text
specs/009-llm-graded-assessment/
├── spec.md              # Feature requirements (input)
├── plan.md              # This file
├── research.md          # Phase 0 output - LLM integration decisions
├── data-model.md        # Phase 1 output - AssessmentLog entity
├── quickstart.md        # Phase 1 output - implementation guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # Assessment API contract
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   └── premium/               # EXISTING (from 008)
│   │       ├── __init__.py
│   │       ├── router.py          # MODIFY: Add assess router include
│   │       ├── adaptive_path.py   # EXISTING (from 008)
│   │       ├── usage.py           # EXISTING (from 008)
│   │       └── assess.py          # NEW: POST /premium/assess endpoint
│   ├── models/
│   │   └── assessment_log.py      # NEW: AssessmentLog SQLAlchemy model
│   ├── schemas/
│   │   └── assessment.py          # NEW: AssessmentRequest, AssessmentResult schemas
│   └── services/
│       ├── llm_service.py         # EXISTING (from 008): Reuse LLM abstraction
│       └── assessment_service.py  # NEW: Grading orchestration, rate limiting, fallback
├── alembic/
│   └── versions/
│       └── 009_create_assessment_logs.py  # NEW: Migration
└── tests/
    ├── conftest.py                        # MODIFY: Add assessment fixtures
    ├── contract/
    │   └── test_assessment_contracts.py   # NEW: Schema validation
    ├── integration/
    │   └── test_assessment_api.py         # NEW: Full endpoint tests
    └── unit/
        └── test_assessment_service.py     # NEW: Service logic tests
```

**Structure Decision**: Assessment endpoint is added to the existing `src/api/premium/` sub-package (established by 008). The `llm_service.py` from 008 is reused for Claude API calls. A new `assessment_service.py` handles assessment-specific orchestration (prompt building, rate limiting, fallback, cost logging). The `assessment_logs` table is a new, self-contained model.

## Design Decisions

### D1: Reuse llm_service.py from 008

The `llm_service.py` created by 008-adaptive-learning-path provides a thin async wrapper around the Anthropic SDK. Assessment grading reuses this module with a different system prompt and message structure. Benefits:
- Single point for LLM configuration (model, timeout, API key)
- Consistent token tracking interface
- Single mock target for all LLM tests

### D2: Single assessment_logs Table for Rate Limiting + Cost Tracking

Instead of separate tables for rate limits and cost logs, a single `assessment_logs` table serves both purposes. Daily usage count is computed via `COUNT(*) WHERE user_id = ? AND created_at >= today_utc`. This avoids sync issues between tables and simplifies the data model.

### D3: Constants-Based Rate Limits (Not DB Config)

Unlike 008's cost ceilings (stored in DB), rate limits are simple constants:
- `DAILY_LIMIT_PRO = 10`
- `DAILY_LIMIT_TEAM = 20`

Rationale: These limits are product decisions that change infrequently. DB config adds unnecessary complexity for MVP. Can be moved to DB config later if admin-configurability is needed.

### D4: Fallback Evaluation on LLM Failure

When the LLM call times out (>30s) or fails, the system returns a simplified evaluation:
- Heuristic score based on answer length relative to expected
- Clear `evaluation_method: "rule-based-fallback"` indicator
- No cost logged (no tokens consumed)
- User advised to resubmit for full evaluation

This ensures feature availability even during LLM outages.

### D5: Question Hash for Privacy-Safe Analytics

Assessment logs store a SHA-256 hash of the question text instead of the full question. This enables:
- Duplicate detection (same question graded multiple times)
- Analytics without storing student-submitted content
- Compliance with data minimization principles

### D6: Score Clamping and Validation

The LLM might return a score outside the valid range. The service clamps the score to `[0, max_points]` after receiving the LLM response, and validates the full response against the Pydantic schema before returning to the user.

## API Design

### Premium Endpoints (New)

| Method | Path | Description | Auth | Rate Limit |
|--------|------|-------------|------|------------|
| `POST` | `/premium/assess` | Submit answer for LLM evaluation | Pro/Team | 10/day (Pro), 20/day (Team) |

### Request/Response Flow

```
1. User → POST /premium/assess {question, student_answer, rubric, max_points}
2. Middleware: verify API key → resolve user
3. Service: check subscription tier (Pro or Team) → 403 if not
4. Service: check daily rate limit → 429 if exceeded
5. Service: validate request fields → 422 if invalid
6. Service: build assessment prompt (system + user message)
7. LLM Service: send to Claude Sonnet (30s timeout)
   ├── Success: parse JSON response, validate with Pydantic, clamp score
   └── Failure: generate fallback evaluation
8. Service: log to assessment_logs (tokens, cost, method)
9. Service: compute remaining_assessments
10. Return: AssessmentResult
```

### Error Responses

| Status | Code | When |
|--------|------|------|
| 403 | `INSUFFICIENT_TIER` | Free or Premium user attempts assessment |
| 422 | `VALIDATION_ERROR` | Missing/invalid fields (question, answer, rubric, max_points) |
| 429 | `RATE_LIMIT_EXCEEDED` | Daily limit reached (includes reset time) |

## Testing Strategy

All LLM calls are mocked — zero real API calls in the test suite.

| Test Type | What | Mock Strategy |
|-----------|------|---------------|
| Contract | Request/response schemas match OpenAPI | N/A (Pydantic schema validation) |
| Integration | Full endpoint flows with mocked DB + LLM | Mock `llm_service.generate()`, mock DB session |
| Unit | Rate limiting, prompt building, fallback, cost logging | Mock DB queries + LLM |

### Key Test Scenarios

| # | Scenario | Expected | Type |
|---|----------|----------|------|
| 1 | Pro user submits valid assessment | 200 + LLM-graded result | Integration |
| 2 | Team user submits valid assessment | 200 + LLM-graded result | Integration |
| 3 | Free user attempts assessment | 403 INSUFFICIENT_TIER | Integration |
| 4 | Premium user attempts assessment | 403 INSUFFICIENT_TIER | Integration |
| 5 | Pro user at limit (10/10) | 429 RATE_LIMIT_EXCEEDED | Integration |
| 6 | Team user at limit (20/20) | 429 RATE_LIMIT_EXCEEDED | Integration |
| 7 | Empty/whitespace answer | 422 VALIDATION_ERROR | Contract |
| 8 | Answer > 4000 chars | 422 VALIDATION_ERROR | Contract |
| 9 | max_points = 0 or > 100 | 422 VALIDATION_ERROR | Contract |
| 10 | LLM timeout (>30s) | 200 + fallback result | Integration |
| 11 | LLM malformed response | 200 + fallback result | Unit |
| 12 | Cost logged correctly | assessment_log created | Unit |
| 13 | Fallback: zero cost logged | estimated_cost = 0 | Unit |
| 14 | remaining_assessments accurate | Correct count in response | Integration |
| 15 | Concurrent submissions count | All count against limit | Unit |
| 16 | Phase 1 quiz endpoint unaffected | POST /quizzes/{id}/submit unchanged | Integration |

## Cost Analysis

| Item | Estimate |
|------|----------|
| Claude Sonnet per assessment | ~800 input + ~700 output tokens ≈ $0.013/request |
| Daily cap per Pro user | 10 × $0.013 = $0.13/day |
| Daily cap per Team user | 20 × $0.013 = $0.26/day |
| Monthly cost (500 Pro, 2 assessments/day avg) | 500 × 2 × 30 × $0.013 = $390/month |
| Monthly cost (worst case, all at limit) | 500 × 10 × 30 × $0.013 = $1,950/month |
| Budget threshold (SC-007) | ≤ $0.02/assessment — within budget |

## Post-Design Constitution Re-Check

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ | Phase 1 APIs fully isolated; no changes to existing routes |
| **II. Selective Hybrid** | ✅ | All 5 conditions verified: feature-scoped, user-initiated, premium-gated, cost-tracked, justified |
| **III. TDD** | ✅ | Test plan covers 16 scenarios across contract, integration, unit; all LLM mocked |
| **V. Deterministic Backend** | ✅ | `/premium/*` namespace, `POST /quizzes/{id}/submit` untouched |
| **VIII. Freemium Model** | ✅ | Pro tier required, Team tier gets 2x limit |
| **IX. Cost Efficiency** | ✅ | $0.013/assessment, daily caps, per-assessment logging |

**Post-Design Check: PASSED**

## Dependencies on 008-Adaptive-Learning-Path

This feature assumes the following from 008 are implemented:

| Dependency | From 008 | Used By 009 |
|------------|----------|-------------|
| `src/api/premium/router.py` | Premium router namespace | Mount `assess.py` |
| `src/api/premium/__init__.py` | Package init | Import |
| `src/services/llm_service.py` | Anthropic SDK wrapper | Send assessment prompt |
| `anthropic` in requirements.txt | SDK dependency | Claude Sonnet calls |
| `ANTHROPIC_API_KEY` in .env | API key config | Authentication |

If 008 is not yet implemented, these dependencies must be created as part of 009's setup tasks.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| LLM response quality varies | Students get inconsistent grading | Structured prompt with explicit rubric criteria; fallback for failures |
| LLM latency exceeds 30s | Poor user experience | 30s timeout with fallback; async consideration for Phase 3 |
| Cost overrun from high adoption | Exceeds budget | Daily rate limits cap per-user cost; monitoring via assessment_logs |
| 008 not implemented yet | Missing premium router infra | Create minimal premium router + llm_service as part of 009 setup |

## Generated Artifacts

| Artifact | Path | Status |
|----------|------|--------|
| Research | `specs/009-llm-graded-assessment/research.md` | ✅ Complete |
| Data Model | `specs/009-llm-graded-assessment/data-model.md` | ✅ Complete |
| API Contract | `specs/009-llm-graded-assessment/contracts/openapi.yaml` | ✅ Complete |
| Quickstart | `specs/009-llm-graded-assessment/quickstart.md` | ✅ Complete |
| Tasks | `specs/009-llm-graded-assessment/tasks.md` | Pending (`/sp.tasks`) |
