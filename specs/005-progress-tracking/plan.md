# Implementation Plan: Progress Tracking System

**Branch**: `005-progress-tracking` | **Date**: 2026-02-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-progress-tracking/spec.md`

## Summary

Implement a deterministic progress tracking system for Course Companion FTE. The system tracks chapter completion status, learning streaks, quiz score history, and achievements using pure database operations. Six API endpoints serve progress summaries, course-specific progress, chapter status updates, streak data, quiz history, and earned achievements. **Zero LLM calls** — all operations are rule-based database reads/writes and computations.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: FastAPI 0.109+, SQLAlchemy 2.0+ (async), asyncpg, pydantic 2.x
**Storage**: PostgreSQL (Neon/Supabase) — new tables: `progress`, `streaks`, `achievements`, `user_achievements`
**Testing**: pytest, pytest-asyncio, pytest-cov, httpx, factory-boy
**Target Platform**: Linux server (Fly.io/Railway)
**Project Type**: Web application (backend only)
**Performance Goals**: All progress queries < 2s (SC-001, SC-005), achievement awarding within same request (SC-006)
**Constraints**: Zero LLM API calls, minimum 80% test coverage, deterministic operations only
**Scale/Scope**: 10K users, courses with 1-1000+ chapters, up to 1000 quiz attempts per user

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| **I. Zero-Backend-LLM** | PASS | All operations are database reads/writes and arithmetic — zero LLM calls |
| **II. Selective Hybrid** | N/A | Phase 1 feature, no hybrid intelligence |
| **III. TDD (NON-NEGOTIABLE)** | PLANNED | Tests first in tasks.md, 80%+ coverage target |
| **IV. Dual Frontend** | PASS | Backend APIs support both ChatGPT App and future Web App |
| **V. Deterministic Backend** | PASS | Same inputs always produce same outputs; streaks use UTC boundaries |
| **VI. Spec-Driven Development** | PASS | Full spec with 6 user stories, edge cases, requirements defined |
| **VII. Agent Skills** | SUPPORTS | Progress APIs feed progress-motivator skill in ChatGPT App |
| **VIII. Freemium Model** | PREPARED | Progress tracking available to Premium+ users per tier model |
| **IX. Cost Efficiency** | PASS | Zero LLM costs — pure computation and database I/O only |

**Constitution Check: PASSED** — All gates clear for Phase 1 progress tracking.

## Project Structure

### Documentation (this feature)

```text
specs/005-progress-tracking/
├── spec.md              # Feature requirements (input)
├── plan.md              # This file
├── research.md          # Phase 0 output - design decisions
├── data-model.md        # Phase 1 output - entity schemas
├── quickstart.md        # Phase 1 output - implementation guide
├── contracts/           # Phase 1 output - OpenAPI specs
│   └── openapi.yaml     # Progress API contract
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
│   │   ├── router.py              # Main router (add progress routes)
│   │   └── progress.py            # NEW: Progress API routes
│   ├── models/
│   │   ├── __init__.py
│   │   ├── progress.py            # NEW: Progress model
│   │   ├── streak.py              # NEW: Streak model
│   │   ├── achievement.py         # NEW: Achievement + UserAchievement models
│   │   └── ...                    # Existing: user.py, course.py, chapter.py, quiz.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── progress.py            # NEW: Progress Pydantic schemas
│   └── services/
│       ├── __init__.py
│       ├── progress_service.py    # NEW: Progress business logic
│       ├── streak_service.py      # NEW: Streak calculation logic
│       └── achievement_service.py # NEW: Achievement evaluation logic
├── tests/
│   ├── conftest.py                # Add progress fixtures
│   ├── contract/
│   │   └── test_progress_contract.py  # NEW: Schema validation
│   ├── integration/
│   │   └── test_progress_api.py       # NEW: API tests
│   └── unit/
│       ├── test_progress_service.py   # NEW: Progress logic tests
│       ├── test_streak_service.py     # NEW: Streak calculation tests
│       └── test_achievement_service.py # NEW: Achievement rule tests
└── alembic/
    └── versions/
        ├── xxx_create_progress.py         # NEW: Progress table
        ├── xxx_create_streaks.py          # NEW: Streaks table
        └── xxx_create_achievements.py     # NEW: Achievements tables
```

**Structure Decision**: Extends existing web application structure from 001-foundational-infrastructure. Adds progress-specific modules following established patterns. Three separate services for separation of concerns: progress (chapter tracking), streak (daily activity), achievement (rule engine).

## Complexity Tracking

No violations — implementation follows established patterns:
- Three new tables (progress, streaks, achievements/user_achievements)
- Standard CRUD API patterns matching existing features 002/004
- Pure function services (no side effects beyond DB writes)
- Achievement rules are simple condition checks, not a rules engine

## Architecture Decisions

### AD-001: Denormalized Streak Storage vs. Computed from Activity Log

**Decision**: Store current_streak and longest_streak as denormalized fields in a `streaks` table, updated on each activity event.

**Rationale**:
- Performance: O(1) read for streak data vs O(N) scanning activity log
- Simplicity: No need for a separate activity_log table
- Reliability: Streak is updated atomically with each progress change
- Spec alignment: FR-012 through FR-015 require streak data, not activity log

**Alternatives Rejected**:
- Activity log table + computed streaks: Requires scanning all activity records per request, growing cost over time
- Cached computed value with TTL: Introduces cache staleness, complexity without benefit

### AD-002: Achievement Evaluation Inline (Same Request)

**Decision**: Evaluate achievement conditions synchronously during the progress update request that triggers them.

**Rationale**:
- Spec requirement: SC-006 states "Achievement awarding occurs automatically within the same request"
- Simplicity: No background job infrastructure needed
- Deterministic: Achievement granted immediately, visible in response
- Performance: Rule checks are fast (simple count queries)

**Alternatives Rejected**:
- Background worker: Adds infrastructure complexity, delays feedback
- Periodic batch check: Violates SC-006, delays gratification
- Event-driven: Over-engineered for Phase 1

### AD-003: Quiz History via Existing QuizAttempt Table

**Decision**: The quiz history endpoint queries the existing `quiz_attempts` table from feature 004, rather than creating a duplicate store.

**Rationale**:
- DRY: QuizAttempt already stores all needed data (quiz_id, user_id, score, passed, created_at)
- Consistency: Single source of truth for quiz attempts
- Spec alignment: FR-016 through FR-018 match QuizAttempt schema exactly

**Alternatives Rejected**:
- Separate quiz_history table: Duplicates data, requires sync
- Materialized view: Over-engineered for Phase 1 query patterns

### AD-004: Status Enum with Bidirectional Transitions

**Decision**: Use a three-value enum (`not_started`, `in_progress`, `completed`) with transitions allowed in any direction.

**Rationale**:
- Spec requirement: FR-010 explicitly allows any direction (supports re-studying)
- Simplicity: No state machine validation needed
- Edge case: User spec says "completed → in_progress" allowed for re-studying

**Alternatives Rejected**:
- Strict forward-only state machine: Violates FR-010
- Numeric progress (0-100%): Over-granular for chapter-level tracking

### AD-005: User Identification via X-User-ID Header

**Decision**: Accept user identity via `X-User-ID` header, consistent with the quiz API pattern from feature 004.

**Rationale**:
- Consistency: Matches existing pattern in quiz submission endpoint
- Phase 1 simplicity: Full auth is out of scope (handled by separate auth system per spec assumptions)
- Future-ready: Easy to replace with JWT claims when auth is implemented

## Implementation Phases

### Phase 0: Research (COMPLETED in research.md)
- Streak calculation algorithm (UTC day boundaries)
- Achievement rule engine design (condition types)
- Progress aggregation query patterns
- Concurrent update handling (last-write-wins)

### Phase 1: Design (COMPLETED in this plan)
- Data model design (data-model.md)
- API contracts (contracts/openapi.yaml)
- Quickstart guide (quickstart.md)

### Phase 2: Tasks (via /sp.tasks)
- TDD implementation tasks
- Test-first approach per constitution

## Risk Analysis

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Streak calculation off by timezone | Low | Medium | All dates UTC, comprehensive unit tests for boundary cases |
| Achievement evaluation slows progress updates | Low | Low | Limit to 3-5 simple condition checks per update |
| Large course aggregation slow (1000+ chapters) | Medium | Low | Indexed queries, count aggregation at DB level |
| Concurrent progress updates race condition | Low | Low | Last-write-wins per spec, upsert with ON CONFLICT |

## Success Criteria Mapping

| Spec Criterion | Implementation |
|----------------|----------------|
| SC-001: Progress summary < 2s | Indexed aggregation queries, no N+1 |
| SC-002: 100% consistency | Atomic upsert operations, transactional writes |
| SC-003: UTC streak accuracy | All dates stored as UTC, streak logic uses UTC day boundaries |
| SC-004: 1-1000+ chapters | COUNT/SUM aggregations at DB level, no in-memory processing |
| SC-005: Quiz history < 2s for 1000 attempts | Indexed query on (user_id, created_at DESC) |
| SC-006: Achievement in same request | Synchronous evaluation after progress update |
| SC-007: 95% findability | Clear API structure, standard REST patterns |
| SC-008: Zero LLM calls | No LLM imports, no AI service dependencies |

## User Story Implementation Mapping

### US-1: View Overall Learning Progress (P1)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| View aggregated progress | GET /users/{user_id}/progress — aggregates across all courses |
| Zero progress user | Return zeros with empty courses array |
| 100% completion | Return 100% with all courses completed |

### US-2: Track Course-Specific Progress (P1)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| 50% completion | GET /users/{user_id}/progress/{course_id} — chapter-by-chapter status |
| Course not started | Return all chapters as "not_started", 0% |
| Mixed status chapters | Return accurate per-chapter status |

### US-3: Update Chapter Completion Status (P1)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| Start chapter | PUT /users/{user_id}/progress/{chapter_id} with status "in_progress" |
| Complete chapter | PUT with status "completed", sets completed_at |
| Non-existent chapter | 404 "chapter_not_found" |
| Regress status | Allowed per FR-010, updates timestamps |

### US-4: Track Learning Streaks (P2)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| 7-day streak | GET /users/{user_id}/streak — returns current and longest |
| Broken streak | Current resets to 1 on gap day |
| No activity | Returns 0 for both streaks |
| Historical best | longest_streak preserved independently of current |

### US-5: View Quiz Performance History (P2)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| Multiple attempts | GET /users/{user_id}/quiz-history — reverse chronological |
| No attempts | Empty list with encouragement indicators |
| Course filter | Optional ?course_id parameter filters results |

### US-6: Earn and View Achievements (P3)

| Acceptance Scenario | Implementation |
|---------------------|----------------|
| First chapter | "First Steps" awarded on first completed chapter |
| Course complete | "Course Complete" awarded when all chapters done |
| View achievements | GET /users/{user_id}/achievements — earned + available |
| No achievements | Shows available achievements to work toward |

## Edge Cases Handled

| Edge Case | Response | Implementation |
|-----------|----------|----------------|
| Orphaned progress (deleted course) | Preserved, marked orphaned | progress records kept, course_id in query returns empty |
| Concurrent updates | Last-write-wins | UPSERT with ON CONFLICT, timestamp validation |
| Timezone differences | UTC boundaries | All dates stored as TIMESTAMPTZ, streak uses UTC date |
| Multiple chapter completions | First completion preserved | completed_at set on first completion, last_accessed updated |

## Dependencies

**Depends On**:
- 001-foundational-infrastructure: Database, Base model, config, test framework
- 002-content-management: Course and Chapter entities
- 004-rule-based-quiz: QuizAttempt table for quiz history

**Depended On By**:
- 007-chatgpt-app-integration: progress-motivator skill calls progress APIs
- 010-web-frontend: Progress dashboard components
- 011-admin-dashboard: Analytics dashboards

## Next Steps

1. Run `/sp.tasks` to generate TDD task list
2. Implement following Red-Green-Refactor cycle
3. Verify 80%+ test coverage before completion
4. Update progress-motivator skill to use new endpoints
