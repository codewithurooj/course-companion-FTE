# Tasks: Search and Access Control System

**Input**: Design documents from `/specs/006-search-access/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: TDD is NON-NEGOTIABLE per constitution. Test tasks are included for every user story — write tests FIRST, verify they FAIL, then implement.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Web app**: `backend/src/`, `backend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Database migration and model changes shared by all user stories

- [x] T001 Create Alembic migration for search columns, GIN index, and trigger in backend/alembic/versions/006_search_access.py
- [x] T002 Add searchable_content (Text) and search_vector (tsvector) columns to Chapter model in backend/src/models/chapter.py
- [x] T003 Add INVALID_QUERY error code to ErrorCode enum in backend/src/schemas/errors.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Pydantic schemas required by ALL user stories — MUST complete before any story implementation

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 [P] Create SearchResult and SearchResponse schemas in backend/src/schemas/search.py
- [x] T005 [P] Create AccessDecision and UpgradePrompt schemas in backend/src/schemas/access.py

**Checkpoint**: Schemas ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Search Course Content (Priority: P1) 🎯 MVP

**Goal**: Learners can search for topics across course content using keyword-based full-text search and receive paginated, relevance-ranked results with highlighted snippets.

**Independent Test**: Enter search queries via `GET /search?q=variables` and verify results return with chapter references, highlighted terms, and relevance scores. Verify empty queries return helpful messages.

**Acceptance Criteria** (from spec):
- Search query returns matching sections with chapter names and highlighted terms (FR-001, FR-003, FR-004)
- Filter results by course_id and chapter_id (FR-005)
- No results returns empty array with helpful message (FR-008)
- Multi-word queries return relevance-ranked results (FR-006)
- Results are paginated (default: 10, max: 50) (FR-007)
- Input sanitized, max 200 chars (FR-009)

### Tests for User Story 1 (RED phase — write first, must FAIL) ⚠️

- [x] T006 [P] [US1] Write contract tests for GET /search response schema validation in backend/tests/contract/test_search_contracts.py
- [x] T007 [P] [US1] Write unit tests for SearchService.search() in backend/tests/unit/test_search_service.py
- [x] T008 [P] [US1] Write integration tests for GET /search endpoint in backend/tests/integration/test_search_api.py

**Contract tests (T006)** must validate:
- SearchResponse schema has required fields: query, results, total_count, page, page_size
- SearchResult schema has required fields: chapter_id, chapter_title, course_id, course_title, content_snippet, relevance_score, chapter_order, is_premium
- Empty results return message field with helpful text
- Pagination defaults: page=1, page_size=10

**Unit tests (T007)** must cover:
- Search with matching query returns ranked results
- Search with no matches returns empty list
- Query truncation at 200 characters
- course_id filter narrows results
- chapter_id filter narrows results
- Pagination offset/limit calculation
- Input sanitization (special characters handled safely)

**Integration tests (T008)** must cover:
- `GET /search?q=variables` returns 200 with matching results
- `GET /search?q=variables&course_id=<uuid>` returns filtered results
- `GET /search?q=nonexistent` returns 200 with empty results and message
- `GET /search?q=python+basics` returns multi-word relevance-ranked results
- `GET /search?q=vars&page=2&page_size=5` returns correct pagination
- `GET /search` without q param returns 422 validation error
- Content snippets contain `<mark>` tags around matched terms

### Implementation for User Story 1 (GREEN phase — make tests pass)

- [x] T009 [US1] Implement SearchService with FTS query logic in backend/src/services/search_service.py
- [x] T010 [US1] Implement GET /search endpoint in backend/src/api/search.py
- [x] T011 [US1] Register search router in backend/src/api/router.py

**SearchService (T009)** must implement:
- `search(session, query, course_id?, chapter_id?, content_type?, page, page_size)` method
- Build `websearch_to_tsquery('english', :query)` for FTS matching
- Use `ts_rank(search_vector, query)` for relevance scoring
- Use `ts_headline('english', searchable_content, query, 'StartSel=<mark>, StopSel=</mark>, MaxWords=35, MinWords=15, MaxFragments=3')` for snippets
- JOIN with courses table to get course_title
- Apply optional course_id, chapter_id filters
- Offset-based pagination: `OFFSET (page-1)*page_size LIMIT page_size`
- Count total results for pagination metadata
- Return helpful message when results empty
- Truncate query to 200 chars, strip leading/trailing whitespace
- Singleton pattern: `get_search_service()`

**Search endpoint (T010)** must implement:
- `GET /search` with query params: q (required), course_id, chapter_id, content_type, page (default 1), page_size (default 10, max 50)
- Call SearchService.search() and return SearchResponse
- Handle DB errors with 503 + graceful message

**Checkpoint**: Search works end-to-end — `GET /search?q=variables` returns results

---

## Phase 4: User Story 2 — Check Content Access (Priority: P1)

**Goal**: System can verify whether a user can access specific content based on their subscription tier, returning a boolean access decision with tier information.

**Independent Test**: Call `GET /access/check?user_id=<uuid>&chapter_id=<uuid>` with various tier/chapter combinations and verify correct access decisions. Free users blocked from chapter 4+; premium/pro/team users access all.

**Acceptance Criteria** (from spec):
- Free-tier users access chapters 1-3 only (FR-012)
- Premium/Pro/Team users access all chapters (FR-013, FR-014, FR-015)
- Returns boolean allowed + user tier info (FR-016)
- Users with no subscription record treated as free (FR-019)
- All decisions rule-based, zero LLM calls (FR-020)

### Tests for User Story 2 (RED phase — write first, must FAIL) ⚠️

- [x] T012 [P] [US2] Write contract tests for GET /access/check response schema validation in backend/tests/contract/test_access_contracts.py
- [x] T013 [P] [US2] Write unit tests for AccessService.get_access_decision() in backend/tests/unit/test_access_service.py
- [x] T014 [P] [US2] Write integration tests for GET /access/check endpoint in backend/tests/integration/test_access_api.py

**Contract tests (T012)** must validate:
- AccessDecision schema has required fields: allowed, user_tier, chapter_id, chapter_title
- When allowed=true: required_tier is null, upgrade_prompt is null
- When allowed=false: required_tier is set, upgrade_prompt is present
- UpgradePrompt schema has required fields: required_tier, benefits, price, cta_text

**Unit tests (T013)** must cover:
- Free user + chapter order 1-3 → allowed=true
- Free user + chapter order 4+ → allowed=false
- Free user + is_premium=true chapter → allowed=false
- Premium user + any chapter → allowed=true
- Pro user + any chapter → allowed=true
- Team user + any chapter → allowed=true
- User with no subscription (None tier) → treated as free
- Invalid tier string → treated as free
- TIER_CONFIG has correct pricing for all tiers

**Integration tests (T014)** must cover:
- `GET /access/check?user_id=<free>&chapter_id=<ch1>` returns allowed=true
- `GET /access/check?user_id=<free>&chapter_id=<ch4>` returns allowed=false
- `GET /access/check?user_id=<premium>&chapter_id=<ch4>` returns allowed=true
- `GET /access/check?user_id=<nonexistent>&chapter_id=<uuid>` returns 404
- `GET /access/check?user_id=<uuid>&chapter_id=<nonexistent>` returns 404
- Missing user_id or chapter_id returns 422

### Implementation for User Story 2 (GREEN phase — make tests pass)

- [x] T015 [US2] Add TIER_CONFIG constant and get_access_decision() method to AccessService in backend/src/services/access_service.py
- [x] T016 [US2] Implement GET /access/check endpoint in backend/src/api/access.py
- [x] T017 [US2] Register access router in backend/src/api/router.py

**AccessService extension (T015)** must implement:
- `TIER_CONFIG` dict with premium/pro/team tiers containing: price, benefits list, cta_text
- `get_access_decision(chapter, user_tier)` method that returns dict with: allowed, user_tier, required_tier, upgrade_prompt
- Access logic: allowed if `is_premium=False` OR `order <= 3` for free tier; always allowed for premium/pro/team
- Build UpgradePrompt from TIER_CONFIG when access denied
- Handle None/invalid tier as free

**Access endpoint (T016)** must implement:
- `GET /access/check` with query params: user_id (required UUID), chapter_id (required UUID)
- Look up user from DB to get subscription_tier (treat missing user as 404)
- Look up chapter from DB (404 if not found)
- Call AccessService.get_access_decision() and return AccessDecision response
- Include chapter_title in response for display

**Checkpoint**: Access check works — free users blocked from premium content, paid users access all

---

## Phase 5: User Story 3 — View Upgrade Prompts for Locked Content (Priority: P2)

**Goal**: Free-tier users see clear upgrade prompts with tier benefits, pricing, and call-to-action when accessing locked content.

**Independent Test**: As a free user, request access to chapter 4 via `GET /access/check` and verify the response includes a complete upgrade prompt with benefits list, pricing, and CTA text matching TIER_CONFIG.

**Acceptance Criteria** (from spec):
- Denied access shows upgrade prompt with premium tier benefits (FR-017)
- Upgrade prompt includes pricing information and call-to-action
- Prompt clearly explains what content becomes available with each tier

**Note**: This story is largely implemented by US2's AccessDecision + UpgradePrompt. The tasks here validate the upgrade prompt content quality and ensure all tier information is present.

### Tests for User Story 3 (RED phase — write first, must FAIL) ⚠️

- [x] T018 [P] [US3] Write upgrade prompt content validation tests in backend/tests/unit/test_access_service.py (append to existing)

**Tests (T018)** must cover:
- Free user denied chapter 4 → upgrade_prompt.required_tier == "premium"
- upgrade_prompt.benefits is non-empty list of strings
- upgrade_prompt.price matches "$9.99/mo" for premium tier
- upgrade_prompt.cta_text is non-empty
- All three paid tiers (premium, pro, team) have entries in TIER_CONFIG
- Each tier has at least 2 benefits listed
- Pro tier benefits mention "Everything in Premium"
- Team tier benefits mention "Everything in Pro"

### Implementation for User Story 3 (GREEN phase — make tests pass)

- [x] T019 [US3] Verify and refine TIER_CONFIG content completeness in backend/src/services/access_service.py

**Checkpoint**: Upgrade prompts display correct, complete tier information for all denied access scenarios

---

## Phase 6: User Story 4 — Filter Search by Content Type (Priority: P3)

**Goal**: Learners can filter search results by content type (text, quiz, example) to find specific kinds of learning materials.

**Independent Test**: Search with `GET /search?q=python&content_type=quiz` and verify only quiz-related results are returned.

**Acceptance Criteria** (from spec):
- Filter by "quiz" returns only quiz-related results
- Filter by "example" returns only code examples and demonstrations

**Note**: This depends on chapters having content_type metadata. Per plan.md follow-ups, this requires content having type metadata in DB. Implementation adds content_type filtering support to SearchService.

### Tests for User Story 4 (RED phase — write first, must FAIL) ⚠️

- [x] T020 [P] [US4] Write content_type filter tests for SearchService in backend/tests/unit/test_search_service.py (append to existing)
- [x] T021 [P] [US4] Write content_type filter integration tests in backend/tests/integration/test_search_api.py (append to existing)

**Unit tests (T020)** must cover:
- Search with content_type="quiz" filters to quiz chapters only
- Search with content_type="text" filters to text chapters only
- Search with content_type="example" filters to example chapters only
- Search with no content_type returns all types

**Integration tests (T021)** must cover:
- `GET /search?q=python&content_type=quiz` returns only quiz results
- `GET /search?q=python&content_type=example` returns only example results
- `GET /search?q=python&content_type=invalid` returns 422 validation error

### Implementation for User Story 4 (GREEN phase — make tests pass)

- [x] T022 [US4] Add content_type column to Chapter model or use quiz relationship for type detection in backend/src/models/chapter.py
- [x] T023 [US4] Add content_type filtering logic to SearchService.search() in backend/src/services/search_service.py
- [x] T024 [US4] Add content_type query parameter validation to GET /search in backend/src/api/search.py

**Checkpoint**: Content type filtering works — `GET /search?q=python&content_type=quiz` returns only quiz chapters

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Coverage verification, edge cases, and cleanup

- [x] T025 Run full test suite with coverage gate: `pytest --cov=src --cov-report=html --cov-fail-under=80`
- [x] T026 Verify all edge cases from spec: query truncation (200 chars), special character handling, DB unavailability graceful error, no-subscription-record defaults to free
- [x] T027 Validate quickstart.md steps work end-to-end per specs/006-search-access/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (model columns must exist for schemas to reference)
- **US1 Search (Phase 3)**: Depends on Phase 2 (needs SearchResponse schema)
- **US2 Access Check (Phase 4)**: Depends on Phase 2 (needs AccessDecision schema) — **can run in parallel with US1**
- **US3 Upgrade Prompts (Phase 5)**: Depends on US2 (extends access decision with prompt content validation)
- **US4 Content Type Filter (Phase 6)**: Depends on US1 (extends search with filtering)
- **Polish (Phase 7)**: Depends on all desired user stories being complete

### User Story Dependencies

```
Phase 1 (Setup) → Phase 2 (Schemas)
                        ├── Phase 3: US1 Search (P1) ──→ Phase 6: US4 Content Type Filter (P3)
                        └── Phase 4: US2 Access (P1) ──→ Phase 5: US3 Upgrade Prompts (P2)
                                                                         │
                                                          Phase 7: Polish ←──────────────┘
```

- **US1 (Search)** and **US2 (Access Check)** are fully independent — can run in parallel
- **US3 (Upgrade Prompts)** depends on US2
- **US4 (Content Type Filter)** depends on US1

### Within Each User Story (TDD Order)

1. Contract tests → must FAIL (RED)
2. Unit tests → must FAIL (RED)
3. Integration tests → must FAIL (RED)
4. Service implementation → unit tests pass (GREEN)
5. Endpoint implementation → contract + integration tests pass (GREEN)
6. Refactor while all tests stay green (REFACTOR)

### Parallel Opportunities

**Phase 2** (both can run in parallel — different files):
```
T004: SearchResult/SearchResponse schemas in schemas/search.py
T005: AccessDecision/UpgradePrompt schemas in schemas/access.py
```

**Phase 3 tests** (all can run in parallel — different test files):
```
T006: Contract tests in tests/contract/test_search_contracts.py
T007: Unit tests in tests/unit/test_search_service.py
T008: Integration tests in tests/integration/test_search_api.py
```

**Phase 4 tests** (all can run in parallel — different test files):
```
T012: Contract tests in tests/contract/test_access_contracts.py
T013: Unit tests in tests/unit/test_access_service.py
T014: Integration tests in tests/integration/test_access_api.py
```

**US1 + US2 implementation** (can run in parallel — different files):
```
T009-T011: Search service + endpoint + router
T015-T017: Access service + endpoint + router
```

---

## Parallel Example: User Story 1

```bash
# Launch all US1 tests in parallel (different files, RED phase):
Task: "Contract test for GET /search in backend/tests/contract/test_search_contracts.py"
Task: "Unit test for SearchService in backend/tests/unit/test_search_service.py"
Task: "Integration test for GET /search in backend/tests/integration/test_search_api.py"
```

## Parallel Example: US1 + US2 (Independent Stories)

```bash
# After Phase 2, both stories can proceed simultaneously:
Story 1 Agent: "Implement SearchService → search endpoint → register router"
Story 2 Agent: "Extend AccessService → access endpoint → register router"
```

---

## Implementation Strategy

### MVP First (US1 Search Only)

1. Complete Phase 1: Setup (T001-T003)
2. Complete Phase 2: Foundational schemas (T004-T005)
3. Complete Phase 3: US1 Search — tests then implementation (T006-T011)
4. **STOP and VALIDATE**: `GET /search?q=variables` works end-to-end
5. Deploy/demo if ready — search delivers immediate user value

### Incremental Delivery

1. Setup + Foundational → Schemas ready
2. **US1 Search** → Test independently → Deploy (MVP!)
3. **US2 Access Check** → Test independently → Deploy
4. **US3 Upgrade Prompts** → Validates prompt content → Deploy
5. **US4 Content Type Filter** → Enhances search → Deploy
6. **Polish** → Coverage gate + edge cases → Final release

### Parallel Team Strategy

With multiple developers after Phase 2:
- **Developer A**: US1 Search (Phase 3) → US4 Content Type Filter (Phase 6)
- **Developer B**: US2 Access Check (Phase 4) → US3 Upgrade Prompts (Phase 5)
- Both streams merge at Phase 7 (Polish)

---

## Summary

| Metric | Count |
|--------|-------|
| **Total Tasks** | 27 |
| **Setup Tasks** | 3 (T001-T003) |
| **Foundational Tasks** | 2 (T004-T005) |
| **US1 Tasks (Search)** | 6 (T006-T011) |
| **US2 Tasks (Access)** | 6 (T012-T017) |
| **US3 Tasks (Upgrade Prompts)** | 2 (T018-T019) |
| **US4 Tasks (Content Type Filter)** | 5 (T020-T024) |
| **Polish Tasks** | 3 (T025-T027) |
| **Test Tasks** | 10 (T006-T008, T012-T014, T018, T020-T021) |
| **Parallelizable Tasks** | 12 marked [P] |
| **Independent Story Pairs** | US1 ∥ US2 (fully parallel) |

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- TDD is mandatory: write tests FIRST (RED), implement to pass (GREEN), refactor (REFACTOR)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- All tasks target `backend/` directory — no frontend tasks (Phase 1 API-only)
