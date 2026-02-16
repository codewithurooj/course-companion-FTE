# Implementation Plan: ChatGPT App Integration

**Branch**: `007-chatgpt-app-integration` | **Date**: 2026-02-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/007-chatgpt-app-integration/spec.md`

## Summary

Create the ChatGPT Custom GPT integration that serves as the conversational frontend for Course Companion FTE. This involves: (1) an OpenAPI 3.1.0 schema mapping 8 backend endpoints as ChatGPT Actions, (2) a structured system prompt defining the educational tutor persona with 4 behavioral skills, (3) an API key authentication middleware for securing backend access from ChatGPT, (4) CORS configuration updates for ChatGPT domains, and (5) a `chatgpt-app/` directory with the app manifest and configuration files. The backend remains fully deterministic (Phase 1)—ChatGPT handles ALL reasoning, tutoring, and adaptation.

## Technical Context

**Language/Version**: Python 3.11, FastAPI 0.109+
**Primary Dependencies**: SQLAlchemy 2.0 (async), asyncpg, Pydantic 2.6+, PyYAML
**Storage**: PostgreSQL (Neon/Supabase); Cloudflare R2 for content
**Testing**: pytest 8.0+, pytest-asyncio, pytest-cov, httpx
**Target Platform**: Linux server (Fly.io/Railway), HTTPS required for ChatGPT Actions
**Project Type**: Web application (backend API + ChatGPT App configuration)
**Performance Goals**: All API responses <1s p95; access check <100ms p99
**Constraints**: Zero backend LLM calls; 80% minimum test coverage; OpenAPI schema ≤30 operations
**Scale/Scope**: 8 ChatGPT Actions, 4 Skills, 1 system prompt, 1 API key middleware

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Zero-Backend-LLM | **PASS** | Backend serves data only; ChatGPT does all reasoning/tutoring |
| II. Selective Hybrid | **N/A** | No hybrid features; all Phase 1 deterministic |
| III. TDD | **PASS** | Tests for API key middleware, CORS, and schema validation come first |
| IV. Dual Frontend | **PASS** | This is the ChatGPT frontend; API remains usable by future web app |
| V. Deterministic Backend | **PASS** | No new LLM calls; only middleware and static config added |
| VI. Spec-Driven | **PASS** | Full spec → plan → tasks workflow followed |
| VII. Agent Skills | **PASS** | 4 skills defined as SKILL.md files, embedded in system prompt |
| VIII. Freemium Model | **PASS** | `checkAccess` action enforces tier-based gating |
| IX. Cost Efficiency | **PASS** | Zero marginal cost—ChatGPT user pays for inference; backend serves data |

**Post-Phase 1 Re-check**: All gates still pass. No constitution violations in design.

## Project Structure

### Documentation (this feature)

```text
specs/007-chatgpt-app-integration/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 research findings
├── data-model.md        # Entity definitions (no new DB tables)
├── quickstart.md        # Setup and test guide
├── skills/
│   ├── concept-explainer.SKILL.md
│   ├── quiz-master.SKILL.md
│   ├── socratic-tutor.SKILL.md
│   └── progress-motivator.SKILL.md
├── contracts/
│   ├── chatgpt-openapi.yaml     # OpenAPI 3.1.0 schema for ChatGPT Actions
│   └── system-prompt.md         # System prompt contract with validation criteria
└── checklists/
    └── requirements.md
```

### Source Code (repository root)

```text
chatgpt-app/                         # NEW: ChatGPT App configuration
├── manifest.yaml                    # App identity, auth config, starters
├── openapi-chatgpt.yaml             # OpenAPI schema (production copy)
├── system-prompt.txt                # System prompt (plain text for GPT Builder)
└── README.md                        # Setup instructions for GPT Builder

backend/
├── src/
│   ├── api/
│   │   ├── router.py               # MODIFY: Add chatgpt-schema endpoint
│   │   └── chatgpt_schema.py       # NEW: Serve OpenAPI schema for ChatGPT
│   ├── middleware/
│   │   └── api_key_auth.py         # NEW: API key auth middleware
│   ├── config.py                    # MODIFY: Add CHATGPT_API_KEY setting
│   └── main.py                      # MODIFY: Register middleware, update CORS
├── tests/
│   ├── unit/
│   │   ├── test_api_key_auth.py     # NEW: API key middleware tests
│   │   └── test_chatgpt_schema.py   # NEW: Schema serving tests
│   ├── integration/
│   │   ├── test_chatgpt_cors.py     # NEW: CORS for ChatGPT domains
│   │   └── test_chatgpt_actions.py  # NEW: Action endpoint validation
│   └── contract/
│       └── test_openapi_contract.py # NEW: OpenAPI schema validation
```

**Structure Decision**: Extends existing `backend/` with minimal additions (1 middleware, 1 schema endpoint). Creates new `chatgpt-app/` directory at project root for GPT Builder configuration files that are NOT backend code.

## Complexity Tracking

No constitution violations to justify. All additions are minimal:
- 1 middleware file (API key auth)
- 1 endpoint (serve ChatGPT-specific OpenAPI schema)
- Static configuration files (manifest, prompt, schema)

## Design Decisions

### D1: API Key Auth vs OAuth 2.0

**Decision**: API Key for Phase 1; OAuth 2.0 deferred to Phase 2.

**Rationale**: OAuth 2.0 requires building an authorization server with token issuance, refresh, and callback handling—estimated 2-3 days. API Key auth provides sufficient security for hackathon demo and can be swapped transparently.

**Implementation**: Middleware checks `Authorization: Bearer <key>` header against `CHATGPT_API_KEY` env var. Returns 401 if invalid.

### D2: ChatGPT-Specific OpenAPI Schema vs FastAPI Auto-Generated

**Decision**: Serve a hand-crafted ChatGPT-specific OpenAPI schema at `/openapi-chatgpt.json`, separate from FastAPI's auto-generated `/openapi.json`.

**Rationale**:
- FastAPI's auto-generated schema includes ALL endpoints (health, admin, etc.)—ChatGPT should only see the 8 tutoring endpoints
- ChatGPT has a 300-char description limit per endpoint; auto-generated descriptions may exceed this
- `operationId` values must be LLM-friendly (e.g., `getChapterContent` not `get_chapter_content_chapters__chapter_id__get`)
- Decouples ChatGPT schema from internal API changes

### D3: User Identity via Headers

**Decision**: User identity (`user_id`, `tier`) passed via `X-User-ID` and `X-User-Tier` request headers.

**Rationale**: Since API Key auth identifies the app (not the user), per-user context must be passed in each request. ChatGPT naturally includes headers defined in the OpenAPI schema. This matches the existing endpoint patterns (features 004-006 already use these headers).

### D4: Skill Embedding in System Prompt

**Decision**: All 4 skills are embedded directly in the system prompt as behavioral sections, NOT as separate GPT configurations.

**Rationale**: A single GPT with skill-routing provides a unified experience. ChatGPT naturally switches between behavioral modes based on trigger keywords. Separate GPTs would fragment the conversation context and user experience.

## Implementation Phases

### Phase A: Backend Changes (TDD)

1. **API Key Auth Middleware** (`src/middleware/api_key_auth.py`)
   - Validate `Authorization: Bearer <key>` header
   - Skip auth for health endpoint and OpenAPI docs
   - Return 401 with clear error message for invalid/missing key
   - Config: `CHATGPT_API_KEY` in Settings

2. **ChatGPT Schema Endpoint** (`src/api/chatgpt_schema.py`)
   - `GET /openapi-chatgpt.json` — Serve the hand-crafted OpenAPI schema
   - Load from `chatgpt-app/openapi-chatgpt.yaml`, convert to JSON
   - Cache in memory (static file, no reason to re-read)

3. **CORS Update** (`src/main.py`)
   - Add `https://chat.openai.com` and `https://chatgpt.com` to allowed origins

4. **Config Update** (`src/config.py`)
   - Add `chatgpt_api_key: str = ""` to Settings

### Phase B: ChatGPT App Configuration

5. **App Manifest** (`chatgpt-app/manifest.yaml`)
   - App name, description, auth config, schema URL

6. **System Prompt** (`chatgpt-app/system-prompt.txt`)
   - Full tutor persona with 4 skills, grounding rules, error handling

7. **OpenAPI Schema** (`chatgpt-app/openapi-chatgpt.yaml`)
   - Production copy of `contracts/chatgpt-openapi.yaml` with real server URL

8. **README** (`chatgpt-app/README.md`)
   - Step-by-step GPT Builder setup instructions

### Phase C: Testing

9. **Contract Tests**: Validate OpenAPI schema against actual API endpoints
10. **Unit Tests**: API key middleware (valid, invalid, missing, skip paths)
11. **Integration Tests**: CORS headers, schema endpoint, action endpoint responses
12. **Manual Test Matrix**: 9 conversation scenarios (see quickstart.md)

## Risk Analysis

1. **OpenAPI Schema Drift**: Hand-crafted schema may diverge from actual API as backend evolves.
   - **Mitigation**: Contract test validates schema against actual endpoints on every test run.

2. **ChatGPT Behavior Inconsistency**: Despite detailed system prompt, ChatGPT may not always follow skill routing perfectly.
   - **Mitigation**: Extensive conversation testing; iterative prompt refinement based on actual behavior.

3. **API Key Exposure**: Single shared API key for demo.
   - **Mitigation**: Rate limiting (future), key rotation capability, monitoring. OAuth 2.0 in Phase 2.

## Definition of Done

- [ ] API key auth middleware implemented and tested
- [ ] ChatGPT-specific OpenAPI schema serves at `/openapi-chatgpt.json`
- [ ] CORS allows ChatGPT domains
- [ ] `chatgpt-app/` directory contains manifest, prompt, schema, README
- [ ] 4 SKILL.md files finalized
- [ ] Contract tests validate OpenAPI schema against actual API
- [ ] Unit tests cover API key middleware
- [ ] Integration tests cover CORS and schema endpoint
- [ ] All tests pass with ≥80% coverage
- [ ] Manual conversation test matrix completed (9 scenarios)
