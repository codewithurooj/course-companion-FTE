<!--
=============================================================================
SYNC IMPACT REPORT
=============================================================================
Version change: 1.0.0 -> 1.1.0
Modified principles:
  - Added Principle III: Test-Driven Development (NON-NEGOTIABLE)
  - Renumbered principles IV through IX
Added sections:
  - Core Principles now has 9 principles (added TDD)
  - Expanded Testing Requirements with TDD details
  - Updated Development Workflow with TDD cycle
Removed sections: None
Templates requiring updates:
  - plan-template.md: ✅ Compatible (Constitution Check section aligns)
  - spec-template.md: ✅ Compatible (user stories and requirements align)
  - tasks-template.md: ✅ Compatible (test tasks come first)
  - phr-template.prompt.md: ✅ Compatible (no changes needed)
Follow-up TODOs: None
=============================================================================
-->

# Course Companion FTE Constitution

## Core Principles

### I. Zero-Backend-LLM Default (NON-NEGOTIABLE for Phase 1)

The backend MUST perform ZERO LLM inference in Phase 1. All intelligent reasoning, explanation, tutoring, and adaptation MUST be delegated to ChatGPT. This principle ensures:

- Near-zero marginal cost per user
- Predictable, scalable infrastructure
- Clear separation of concerns between deterministic backend and AI frontend

**Rationale**: Starting with Zero-Backend-LLM architecture enables massive scalability at minimal cost ($0.002-$0.004 per user/month) and enforces cost discipline from day one.

**Violations result in immediate disqualification from Phase 1.**

### II. Selective Hybrid Intelligence (Phase 2+ Only)

Backend LLM calls are permitted ONLY when ALL conditions are met:

- Feature-scoped: Limited to specific, isolated features
- User-initiated: User explicitly requests the feature
- Premium-gated: Available only to paid users
- Cost-tracked: Per-user cost monitoring implemented
- Justified: Written justification why zero-LLM design cannot achieve the same goal

**Rationale**: Hybrid features must demonstrate clear value that justifies their operational complexity and cost.

### III. Test-Driven Development (NON-NEGOTIABLE)

All features MUST be developed using the TDD (Test-Driven Development) approach following the Red-Green-Refactor cycle:

**The TDD Cycle**:
1. **RED**: Write a failing test that defines expected behavior
2. **GREEN**: Write the minimum code necessary to pass the test
3. **REFACTOR**: Improve code quality while keeping tests green
4. **REPEAT**: Continue until feature is complete

**TDD Rules**:
- Tests MUST be written BEFORE implementation code
- Tests MUST fail before implementation (verify the test works)
- Write only enough code to pass the current test
- Never skip or comment out failing tests
- Run tests after every code change
- Maintain minimum 80% test coverage

**Test Types Required**:
| Test Type | Purpose | Location |
|-----------|---------|----------|
| Unit Tests | Test individual functions/methods in isolation | `tests/unit/` |
| Integration Tests | Test API endpoints and user journeys | `tests/integration/` |
| Contract Tests | Validate request/response schemas | `tests/contract/` |
| E2E Tests (Phase 3) | Test full user flows in browser | `tests/e2e/` |

**Testing Stack**:
- Backend: pytest, pytest-cov, httpx (async client)
- Frontend: Vitest, Playwright
- Coverage: Minimum 80% for all code

**Rationale**: TDD ensures code quality, prevents regressions, documents behavior through tests, and enables confident refactoring. No feature is considered complete without passing tests.

**Violations**: Code without corresponding tests will NOT be merged.

### IV. Dual Frontend Architecture

The system MUST support two frontends with shared backend but separate codebases:

- **ChatGPT App** (Phase 1 & 2): Conversational UI via OpenAI Apps SDK
- **Web App** (Phase 3): Full LMS dashboard via Next.js/React

Each frontend MUST be independently deployable and testable.

**Rationale**: Dual frontends maximize user reach (800M+ ChatGPT users) while providing full-featured web experience.

### V. Deterministic Backend (Phase 1)

Phase 1 backend MUST be purely deterministic, limited to:

- **ALLOWED**: Content APIs, Navigation APIs, Quiz APIs (rule-based grading), Progress APIs, Search APIs (keyword/semantic), Access Control
- **FORBIDDEN**: LLM API calls, RAG summarization, prompt orchestration, agent loops, content generation

**Rationale**: Deterministic backends are auditable, testable, predictable, and infinitely scalable.

### VI. Spec-Driven Development

All features MUST be defined through specifications before implementation:

1. Feature specification captures requirements (spec.md)
2. Implementation plan captures architecture (plan.md)
3. Tasks capture implementation steps (tasks.md)
4. Prompt History Records capture decisions (history/prompts/)

**Rationale**: "Your Spec is your Source Code" - well-defined specs enable AI agents to manufacture high-quality code consistently.

### VII. Agent Skills Architecture

Educational behaviors MUST be encoded as Agent Skills (SKILL.md files) containing:

- Metadata: Name, description, trigger keywords
- Purpose: What the skill accomplishes
- Workflow: Step-by-step procedure
- Response Templates: Example outputs
- Key Principles: Guidelines and constraints

Required skills: concept-explainer, quiz-master, socratic-tutor, progress-motivator

**Rationale**: Skills ensure 99%+ consistency in educational delivery across unlimited concurrent sessions.

### VIII. Freemium Monetization Model

The system MUST implement tiered access control:

| Tier | Price | Features |
|------|-------|----------|
| Free | $0 | First 3 chapters, basic quizzes, ChatGPT tutoring |
| Premium | $9.99/mo | All chapters, all quizzes, progress tracking |
| Pro | $19.99/mo | Premium + Adaptive Path + LLM Assessments |
| Team | $49.99/mo | Pro + Analytics + Multiple seats |

**Rationale**: Freemium model enables user acquisition while hybrid features justify premium pricing.

### IX. Cost Efficiency

All features MUST be cost-justified:

- Phase 1 total cost: $16-41/month for 10K users ($0.002-$0.004/user)
- Phase 2 hybrid features: Track per-request costs ($0.014-$0.09/request)
- All cost analysis MUST be documented before implementation

**Rationale**: The Digital FTE thesis delivers 85-90% cost savings vs human tutors; architecture must preserve this advantage.

## Technical Standards

### Technology Stack

| Component | Technology | Phase |
|-----------|-----------|-------|
| Backend | FastAPI (Python) | 1, 2, 3 |
| ChatGPT Frontend | OpenAI Apps SDK | 1, 2 |
| Web Frontend | Next.js / React | 3 |
| Content Storage | Cloudflare R2 | 1, 2, 3 |
| Database | Neon/Supabase PostgreSQL | 1, 2, 3 |
| Compute | Fly.io/Railway | 1, 2, 3 |

### Required Phase 1 Features

All teams MUST implement these 6 features:

1. **Content Delivery**: Backend serves content verbatim; ChatGPT explains at learner's level
2. **Navigation**: Backend returns next/previous chapters; ChatGPT suggests optimal path
3. **Grounded Q&A**: Backend returns relevant sections; ChatGPT answers using content only
4. **Rule-Based Quizzes**: Backend grades with answer key; ChatGPT presents and encourages
5. **Progress Tracking**: Backend stores completion/streaks; ChatGPT celebrates and motivates
6. **Freemium Gate**: Backend checks access rights; ChatGPT explains premium gracefully

### API Design Standards

- Content APIs: `GET /chapters/{id}`, `GET /chapters/{id}/next`
- Quiz APIs: `POST /quizzes/{id}/submit` (rule-based grading only)
- Progress APIs: `PUT /progress/{user_id}`
- Search APIs: `GET /search?q={query}`
- Access Control: `GET /access/check`

### Testing Requirements (TDD Enforced)

**Test Coverage Requirements**:
- Minimum 80% code coverage for all features
- 100% coverage for critical paths (authentication, payment, access control)
- All API endpoints MUST have contract tests
- All user stories MUST have integration tests

**Test Execution Order** (per feature):
1. Write contract tests first (API schemas)
2. Write integration tests (user journeys)
3. Write unit tests (business logic)
4. Implement code to pass tests
5. Verify coverage meets threshold

**Testing Stack**:
```
Backend:
  - pytest              # Test framework
  - pytest-cov          # Coverage reporting
  - pytest-asyncio      # Async test support
  - httpx               # Async HTTP client for API tests
  - factory-boy         # Test data factories

Frontend (Phase 3):
  - vitest              # Unit test framework
  - @testing-library    # Component testing
  - playwright          # E2E testing
```

**Test Commands**:
```bash
# Run all tests with coverage
pytest --cov=src --cov-report=html --cov-fail-under=80

# Run specific test types
pytest tests/unit/
pytest tests/integration/
pytest tests/contract/
```

**Phase 1 Constraints**:
- Zero LLM calls in test suite
- All tests must be deterministic (no flaky tests)
- Tests must run in CI/CD pipeline

### Security Standards

- No secrets or tokens in code; use `.env` files
- All user data encrypted at rest
- Access control enforced at API layer
- Audit logging for security events

## Development Workflow

### Phase Progression

```text
Phase 1: Zero-Backend-LLM (ChatGPT App + Deterministic Backend)
    ↓
Phase 2: Hybrid Intelligence (Premium Features, max 2 hybrid features)
    ↓
Phase 3: Web App (Full LMS Dashboard)
```

### Feature Development Process (TDD Workflow)

```
┌─────────────────────────────────────────────────────────────────┐
│  SPEC → PLAN → TASKS → RED → GREEN → REFACTOR → COVERAGE CHECK │
└─────────────────────────────────────────────────────────────────┘
```

1. **Specify** (`/sp.specify`): Create feature spec with user stories and acceptance criteria
2. **Plan** (`/sp.plan`): Design implementation with architecture decisions
3. **Task** (`/sp.tasks`): Generate task list — TEST TASKS COME FIRST
4. **Implement** (`/sp.implement`): Execute tasks using TDD cycle:
   - **RED**: Write failing test for the task
   - **GREEN**: Write minimum code to pass the test
   - **REFACTOR**: Improve code quality while tests stay green
   - **VERIFY**: Run full test suite, check coverage
5. **Review**: Validate against spec, constitution, and coverage threshold

**Task Order in tasks.md**:
```
Phase 1: Setup
Phase 2: Foundational
Phase 3+: User Stories
  └── For each user story:
      ├── Contract tests (write first, must fail)
      ├── Integration tests (write second, must fail)
      ├── Implementation (make tests pass)
      └── Checkpoint: verify story works independently
```

**Definition of Done**:
- [ ] All tests pass
- [ ] Coverage ≥ 80%
- [ ] No skipped or commented tests
- [ ] Code reviewed
- [ ] Spec acceptance criteria met

### Deliverables Checklist

Required submissions:
- [ ] Source Code (GitHub repo with README)
- [ ] Architecture Diagram (PNG/PDF)
- [ ] Spec Document (Markdown)
- [ ] Cost Analysis (Markdown/PDF)
- [ ] Demo Video (MP4, 5 min)
- [ ] API Documentation (OpenAPI/Swagger)
- [ ] ChatGPT App Manifest (YAML)

## Governance

### Constitution Authority

This constitution supersedes all other practices. All PRs, reviews, and implementations MUST verify compliance with these principles.

### Amendment Procedure

1. Propose amendment with rationale
2. Document impact on existing features
3. Update all dependent templates and artifacts
4. Increment version according to semantic versioning:
   - MAJOR: Backward incompatible principle changes
   - MINOR: New principles or significant expansions
   - PATCH: Clarifications and refinements

### Compliance Review

- **Phase 1 Gate**: Code review + API audit confirms ZERO backend LLM calls
- **Phase 2 Gate**: Hybrid features verified as premium-gated, user-initiated, cost-tracked
- **Phase 3 Gate**: Web app demonstrates all required features

### Architectural Decision Records

Significant decisions MUST be documented as ADRs when they:
- Have long-term consequences (framework, data model, API design)
- Consider multiple viable alternatives
- Influence system architecture cross-cutting concerns

**Version**: 1.1.0 | **Ratified**: 2026-02-04 | **Last Amended**: 2026-02-04
