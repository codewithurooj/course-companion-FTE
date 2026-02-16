# Implementation Plan: Adaptive Learning Path

**Branch**: `008-adaptive-learning-path` | **Date**: 2026-02-13 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/008-adaptive-learning-path/spec.md`

## Summary

Implement the Adaptive Learning Path — Course Companion FTE's first Phase 2 hybrid-intelligence feature. The backend aggregates a user's quiz scores, chapter progress, and time-on-task into a `LearningProfile`, then sends a structured prompt to an external LLM (Claude Sonnet) to generate personalized chapter recommendations with natural language reasoning. The feature is gated to Pro-tier (or higher) subscribers, tracks per-request token/cost usage, and enforces a configurable monthly cost ceiling per user. All premium endpoints live under a dedicated `/premium/*` route namespace, fully isolated from Phase 1 deterministic APIs.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, pydantic 2.x, anthropic (Python SDK for Claude API)
**Storage**: PostgreSQL (Neon/Supabase) — new tables: `usage_records`, `cost_ceilings`
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx, factory-boy, unittest.mock (LLM mocking)
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend only — Phase 2)
**Performance Goals**: Path generation < 10s end-to-end (SC-001), usage summary < 2s (SC-004)
**Constraints**: LLM calls ONLY for Pro-tier, user-initiated, cost-tracked; 80%+ test coverage; Phase 1 APIs unaffected
**Scale/Scope**: 10K users, ~5% Pro-tier adoption = ~500 concurrent Pro users

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ JUSTIFIED | Phase 2 feature — LLM calls justified per Principle II conditions |
| **II. Selective Hybrid** | ✅ PASS | Feature-scoped (adaptive path only), user-initiated (FR-004), premium-gated (Pro tier, FR-006), cost-tracked (FR-009), justified (spec §Why LLM Required) |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | All LLM calls mocked in tests; contract → integration → unit order |
| **IV. Dual Frontend** | ✅ PASS | Backend APIs consumed by ChatGPT App (Phase 2); web frontend (Phase 3) |
| **V. Deterministic Backend** | ✅ ISOLATED | Premium routes in `/premium/*` namespace; Phase 1 APIs untouched |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec with 5 user stories, 13 acceptance scenarios, 20 FRs |
| **VII. Agent Skills** | ✅ SUPPORTS | Path output feeds ChatGPT agent for conversational delivery |
| **VIII. Freemium Model** | ✅ PASS | Pro-tier ($19.99/mo) gate; expired subscriptions blocked |
| **IX. Cost Efficiency** | ✅ PASS | Per-user cost ceiling, token tracking, configurable limits |

**Constitution Check: PASSED** — All Principle II conditions are satisfied.

### Complexity Justification (Principle II Hybrid Violation)

| Condition | Evidence |
|-----------|----------|
| Feature-scoped | Only `/premium/adaptive-path` triggers LLM |
| User-initiated | FR-004: Explicit action required, no background generation |
| Premium-gated | FR-006: Pro-tier or higher verified before processing |
| Cost-tracked | FR-009: Every invocation logged with tokens + cost |
| Justified | Spec §Why LLM Required: combinatorial pattern recognition, contextual reasoning, NL explanations, pedagogical sequencing |

## Project Structure

### Documentation (this feature)

```text
specs/008-adaptive-learning-path/
├── spec.md              # Feature requirements (input)
├── plan.md              # This file
├── research.md          # Phase 0 output - LLM integration decisions
├── data-model.md        # Phase 1 output - UsageRecord, CostCeiling entities
├── quickstart.md        # Phase 1 output - implementation guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # Premium API contract
├── checklists/
│   └── requirements.md  # Requirements checklist
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── api/
│   │   ├── router.py              # Add premium router include
│   │   └── premium/               # NEW: Premium route namespace
│   │       ├── __init__.py
│   │       ├── router.py          # Premium sub-router
│   │       ├── adaptive_path.py   # NEW: Adaptive path endpoint
│   │       └── usage.py           # NEW: Usage summary endpoint
│   ├── models/
│   │   ├── usage_record.py        # NEW: AI invocation log
│   │   └── cost_ceiling.py        # NEW: Per-user cost limit config
│   ├── schemas/
│   │   ├── premium.py             # NEW: Premium feature schemas
│   │   └── usage.py               # NEW: Usage tracking schemas
│   └── services/
│       ├── adaptive_path_service.py  # NEW: LearningProfile + LLM orchestration
│       ├── usage_service.py          # NEW: Token/cost tracking + ceiling checks
│       └── llm_service.py            # NEW: LLM client abstraction (Anthropic SDK)
├── tests/
│   ├── conftest.py                 # Add premium fixtures
│   ├── contract/
│   │   └── test_premium_contracts.py  # NEW: Premium API schema tests
│   ├── integration/
│   │   ├── test_adaptive_path_api.py  # NEW: Path generation e2e
│   │   └── test_usage_api.py          # NEW: Usage tracking e2e
│   └── unit/
│       ├── test_adaptive_path_service.py  # NEW: LearningProfile + grading logic
│       ├── test_usage_service.py          # NEW: Ceiling enforcement logic
│       └── test_llm_service.py            # NEW: LLM client unit tests
```

**Structure Decision**: Premium features are isolated in `src/api/premium/` sub-package with its own router, keeping Phase 1 routes completely untouched (FR-015, FR-016, FR-017). Services follow the existing singleton pattern. New models extend the existing `Base` class.

## Complexity Tracking

> No constitution violations requiring justification — Principle II conditions are all satisfied.

## Design Decisions

### D1: LLM Service Abstraction

The `llm_service.py` provides a thin wrapper around the Anthropic Python SDK. This isolates the LLM dependency to a single module, making it easy to:
- Mock in all tests (no real LLM calls in test suite)
- Swap providers if needed
- Track tokens/costs at the call boundary

### D2: Premium Route Namespace

All hybrid endpoints live under `/premium/*` prefix via a dedicated FastAPI sub-router. The main `router.py` includes this sub-router with a prefix. Phase 1 routes are completely untouched.

### D3: Cost Ceiling as Database Config

Cost ceilings are stored in a `cost_ceilings` table (not hardcoded), configurable per tier. This satisfies FR-011 (configurable) and Assumption 6 (admin-configurable). A default row is seeded for Pro tier.

### D4: LearningProfile as Computed View

`LearningProfile` is NOT a persisted model — it's computed on-demand by aggregating quiz attempts and progress records. This avoids data staleness and keeps the source of truth in Phase 1 tables.

### D5: Usage Reset via Billing Cycle Query

Monthly usage resets are handled by query filters (WHERE created_at >= billing_cycle_start) rather than batch jobs. This avoids cron dependencies and ensures real-time accuracy.

## API Design

### Premium Endpoints

| Method | Path | Description | Auth |
|--------|------|-------------|------|
| `POST` | `/premium/adaptive-path` | Generate personalized learning path | Pro+ |
| `GET` | `/premium/usage` | Get user's monthly usage summary | Pro+ |
| `GET` | `/premium/usage/details` | Get detailed usage breakdown | Pro+ |

### Key Flows

**Path Generation Flow:**
```
1. User → POST /premium/adaptive-path
2. Middleware: verify API key → resolve user
3. Service: check subscription tier (Pro+)
4. Service: check cost ceiling (< monthly limit)
5. Service: build LearningProfile from quiz_attempts + progress
6. Service: validate sufficient data (≥ 2 quizzes)
7. LLM Service: send structured prompt to Claude Sonnet
8. Service: log UsageRecord (tokens, cost)
9. Service: check 80% warning threshold
10. Return: AdaptivePath response (chapters, focus areas, reasoning, warnings)
```

**Usage Summary Flow:**
```
1. User → GET /premium/usage
2. Middleware: verify API key → resolve user
3. Service: check subscription tier (Pro+)
4. Service: aggregate usage_records for current billing cycle
5. Return: UsageSummary (requests, tokens, cost, remaining allowance)
```

## Testing Strategy

All LLM calls are mocked — zero real API calls in the test suite.

| Test Type | What | Mock Strategy |
|-----------|------|---------------|
| Contract | Request/response schemas match OpenAPI | N/A (schema validation) |
| Integration | Full endpoint flows with DB | Mock `llm_service.generate()` |
| Unit | LearningProfile aggregation, ceiling logic | Mock DB queries + LLM |

### Key Test Scenarios

1. Pro user with sufficient data → successful path generation
2. Pro user with no quiz data → insufficient data message
3. Pro user mastered all content → congratulations response
4. Free/Premium user → 403 with upgrade prompt
5. Expired Pro user → 403 with renewal prompt
6. User at 80% ceiling → warning in response
7. User at 100% ceiling → blocked with friendly message
8. LLM service unavailable → graceful error, no partial results
9. Billing cycle reset → fresh usage allowance
10. Browsing without request → no AI triggered

## Cost Analysis

| Item | Estimate |
|------|----------|
| Claude Sonnet per request | ~1K input + 500 output tokens ≈ $0.009/request |
| Monthly ceiling (Pro default) | $5.00/user/month (~550 requests) |
| Expected usage | 5-10 requests/user/month |
| Monthly cost (500 Pro users) | $22.50–$45.00 |

## Post-Design Constitution Re-Check

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ | Phase 1 APIs fully isolated; no changes to existing routes |
| **II. Selective Hybrid** | ✅ | All 5 conditions verified in design |
| **III. TDD** | ✅ | Test plan covers contracts, integration, unit; all LLM mocked |
| **V. Deterministic Backend** | ✅ | `/premium/*` namespace fully separated |
| **IX. Cost Efficiency** | ✅ | Per-user ceiling, token tracking, $0.009/request |

**Post-Design Check: PASSED**
