# Implementation Plan: Rule-Based Quiz System

**Branch**: `004-rule-based-quiz` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-rule-based-quiz/spec.md`

## Summary

Implement a deterministic rule-based quiz system for Course Companion FTE. The system supports three question types (multiple choice, true/false, fill-in-blank) with exact-match grading—NO LLM inference. Features include quiz retrieval (hiding answers), quiz submission with instant grading, per-question feedback, and attempt history tracking.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, pydantic 2.x
**Storage**: PostgreSQL (Neon/Supabase) - new `quiz_attempts` table
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx, factory-boy
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend only)
**Performance Goals**: Grading < 500ms for 50 questions (SC-002)
**Constraints**: Zero LLM API calls, minimum 80% test coverage, deterministic grading
**Scale/Scope**: 10K users, unlimited quiz attempts per user

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | ✅ PASS | Pure rule-based grading - exact match only, no LLM calls |
| **II. Selective Hybrid** | ✅ N/A | Phase 1 feature, no hybrid intelligence |
| **III. TDD (NON-NEGOTIABLE)** | ✅ PLANNED | Tests first in tasks.md, 80%+ coverage target |
| **IV. Dual Frontend** | ✅ PASS | Backend APIs support ChatGPT App integration |
| **V. Deterministic Backend** | ✅ PASS | Same inputs → same outputs, auditable grading logic |
| **VI. Spec-Driven Development** | ✅ PASS | Full spec exists with 3 user stories, edge cases defined |
| **VII. Agent Skills** | ✅ SUPPORTS | Quiz APIs feed quiz-master skill in ChatGPT App |
| **VIII. Freemium Model** | ✅ PREPARED | Quiz access gating handled by separate 006-search-access feature |
| **IX. Cost Efficiency** | ✅ PASS | Zero LLM costs - pure computation only |

**Constitution Check: PASSED** - All gates clear for Phase 1 rule-based quiz.

## Project Structure

### Documentation (this feature)

```text
specs/004-rule-based-quiz/
├── spec.md              # Feature requirements (input)
├── plan.md              # This file
├── research.md          # Phase 0 output - grading algorithm decisions
├── data-model.md        # Phase 1 output - QuizAttempt entity
├── quickstart.md        # Phase 1 output - implementation guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # Quiz API contract
├── checklists/
│   └── requirements.md  # Requirements checklist
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── router.py           # Main router (add quiz routes)
│   │   └── quiz.py             # NEW: Quiz API routes
│   ├── models/
│   │   ├── __init__.py
│   │   ├── quiz.py             # Quiz model (enhance with relationship)
│   │   └── quiz_attempt.py     # NEW: QuizAttempt model
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── quiz.py             # NEW: Quiz Pydantic schemas
│   └── services/
│       ├── __init__.py
│       └── quiz_service.py     # NEW: Grading service
├── tests/
│   ├── conftest.py             # Add quiz fixtures
│   ├── contract/
│   │   └── test_quiz_contract.py   # NEW: Schema validation
│   ├── integration/
│   │   └── test_quiz_api.py        # NEW: API tests
│   └── unit/
│       └── test_quiz_service.py    # NEW: Grading logic tests
└── alembic/
    └── versions/
        └── xxx_create_quiz_attempts.py  # NEW: Migration
```

**Structure Decision**: Extends existing web application structure from 001-foundational-infrastructure. Adds quiz-specific modules following established patterns.

## Complexity Tracking

No violations - implementation follows established patterns:
- Single new table (quiz_attempts)
- Standard CRUD API patterns
- Pure function grading service (no side effects)

## Architecture Decisions

### AD-001: Pure Function Grading Service

**Decision**: Implement grading as pure functions with no side effects or external dependencies.

**Rationale**:
- Deterministic: Same inputs always produce same outputs
- Testable: No mocking required for unit tests
- Fast: In-memory computation only
- Auditable: Logic is transparent and reviewable

**Alternatives Rejected**:
- Grading in API layer: Mixes concerns, harder to test
- Grading microservice: Over-engineered for Phase 1

### AD-002: JSONB for Answers Storage

**Decision**: Store submitted answers as JSONB in quiz_attempts table.

**Rationale**:
- Flexible: Supports different answer types (string, boolean)
- Queryable: PostgreSQL JSONB supports indexing if needed later
- Simple: No need for separate answers table
- Consistent: Matches quiz.questions JSONB pattern

**Alternatives Rejected**:
- Separate answers table: Over-normalized for Phase 1
- Serialized JSON string: Loses queryability

### AD-003: Hide Answers on GET, Reveal on POST

**Decision**: Quiz retrieval excludes correct_answer and explanation fields. These are included only in graded response.

**Rationale**:
- Security: Prevents answer inspection via network tools
- Standard: Matches typical quiz application patterns
- UX: Explanations shown after answer encourages learning

**Alternatives Rejected**:
- Always hide answers: Removes feedback value
- Client-side filtering: Leaks answers in payload

### AD-004: Unlimited Retakes by Default

**Decision**: Users can submit the same quiz unlimited times. Each attempt is stored separately.

**Rationale**:
- Pedagogy: Practice improves learning outcomes
- Simplicity: No attempt limiting logic needed
- Progress tracking: Historical attempts enable analytics
- Spec requirement: Explicitly allows unlimited retakes

**Alternatives Rejected**:
- Limited attempts: Adds complexity, reduces learning value
- Overwrite previous: Loses historical data

## Implementation Phases

### Phase 0: Research (COMPLETED in research.md)
- ✅ Question type schema design
- ✅ Deterministic grading algorithm
- ✅ Quiz attempt persistence pattern
- ✅ API response design for security
- ✅ Error handling for edge cases

### Phase 1: Design (COMPLETED in this plan)
- ✅ Data model design (data-model.md)
- ✅ API contracts (contracts/openapi.yaml)
- ✅ Quickstart guide (quickstart.md)

### Phase 2: Tasks (via /sp.tasks)
- TDD implementation tasks
- Test-first approach per constitution

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Grading edge cases missed | Low | Medium | Comprehensive unit tests for all question types |
| Performance on large quizzes | Low | Low | Benchmark grading function, optimize if needed |
| Answer format variations | Medium | Low | Strict schema validation, clear API documentation |
| Fill-in-blank ambiguity | Medium | Medium | Clear spec: case-insensitive, trim whitespace only |

## Success Criteria Mapping

| Spec Criterion | Implementation |
|----------------|----------------|
| SC-001: Retrieve and complete quiz | GET /chapters/{id}/quiz + POST /quizzes/{id}/submit |
| SC-002: Grading < 500ms for 50 questions | Pure function grading, no I/O during computation |
| SC-003: 100% deterministic grading | Same inputs → same outputs, no randomness |
| SC-004: Attempts persisted and retrievable | quiz_attempts table with history endpoint |
| SC-005: Immediate feedback per question | per_question_feedback array in response |
| SC-006: All 3 question types supported | Discriminated union with type-specific grading |

## User Story Implementation Mapping

### US-1: Student Takes Chapter Quiz (P1)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| Retrieve quiz without answers | GET /chapters/{chapter_id}/quiz - filters out correct_answer, explanation |
| Submit for graded result | POST /quizzes/{quiz_id}/submit returns QuizResult |
| Feedback for each question | per_question_feedback array with is_correct, explanation |

### US-2: Quiz Attempt Tracking (P2)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| Store attempt on submission | QuizAttempt created in POST handler |
| Historical attempts queryable | GET /users/{user_id}/quizzes/{quiz_id}/attempts |

### US-3: Multiple Question Types (P3)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| Multiple choice grading | Exact match on option ID (case-insensitive) |
| True/false grading | Boolean equality (handles string "true"/"false") |
| Fill-in-blank grading | Case-insensitive, whitespace-trimmed match |

## Edge Cases Handled

| Edge Case | Response | Implementation |
|-----------|----------|----------------|
| Chapter has no quiz | 404 "no_quiz_for_chapter" | Check quiz exists for chapter_id |
| Extra question IDs in submission | Ignored | Filter to known question IDs |
| Missing answers | Graded as incorrect | Default None → False in grade_answer |
| Invalid question IDs | 400 with invalid_ids list | validate_submission_questions() |
| Fill-in-blank whitespace | Trimmed before comparison | str(answer).strip() |

## Dependencies

**Depends On**:
- 001-foundational-infrastructure: Database, models, test framework
- 002-content-management: Chapter entity

**Depended On By**:
- 005-progress-tracking: Uses quiz attempts for completion tracking
- 007-chatgpt-app-integration: quiz-master skill calls quiz APIs

## Next Steps

1. Run `/sp.tasks` to generate TDD task list
2. Implement following Red-Green-Refactor cycle
3. Verify 80%+ test coverage before completion
4. Update quiz-master skill to use new endpoints
