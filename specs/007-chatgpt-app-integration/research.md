# Research: ChatGPT App Integration

**Feature**: 007-chatgpt-app-integration | **Date**: 2026-02-08

## Research Task 1: Custom GPT Actions Format & Constraints

### Decision
Use OpenAPI 3.1.0 schema to define Actions that ChatGPT invokes against the Course Companion backend. Actions are the mechanism by which Custom GPTs call external APIs.

### Findings

**OpenAPI Schema Requirements**:
- Must use OpenAPI 3.1.0 (JSON or YAML)
- Each endpoint description: max 300 characters
- Each parameter description: max 700 characters
- Maximum 30 operations per GPT
- Request/response payload limit: 100,000 characters each
- `operationId` becomes the function name ChatGPT sees and uses

**Course Companion Mapping** (8 operations, well under 30 limit):

| Action (operationId) | Backend Endpoint | Purpose |
|----------------------|-----------------|---------|
| `getChapterContent` | `GET /chapters/{chapter_id}` | Retrieve chapter text |
| `getNextChapter` | `GET /chapters/{chapter_id}/next` | Navigate forward |
| `getChapterQuiz` | `GET /chapters/{chapter_id}/quiz` | Get quiz questions |
| `submitQuiz` | `POST /quizzes/{quiz_id}/submit` | Grade answers |
| `getUserProgress` | `GET /users/{user_id}/progress` | Overall progress |
| `searchContent` | `GET /search?q={query}` | Find content |
| `checkAccess` | `GET /access/check` | Freemium gating |
| `getUserStreak` | `GET /users/{user_id}/streak` | Streak data |

### Alternatives Considered
- **OpenAI Apps SDK (Assistants API)**: More powerful but requires hosting, higher cost, and OpenAI API key usage—violates Phase 1 zero-LLM-cost principle for the backend
- **ChatGPT Plugins (deprecated)**: Replaced by Custom GPTs with Actions

---

## Research Task 2: Authentication Strategy

### Decision
Use API Key authentication for MVP, with OAuth 2.0 as Phase 2 upgrade path.

### Rationale
- Custom GPTs support three auth methods: None, API Key, OAuth 2.0
- OAuth 2.0 requires a full authorization server implementation (out of scope for Phase 1)
- API Key auth is simpler, faster to implement, and sufficient for demo/hackathon
- User identity can be passed via headers (`X-User-ID`, `X-User-Tier`) which ChatGPT will include per the OpenAPI schema

### Implementation
- API Key sent in `Authorization: Bearer <key>` header
- Backend validates key via middleware
- User context (`user_id`, `tier`) provided by ChatGPT in request headers
- For hackathon demo: single shared API key; production: per-user keys via OAuth

### Alternatives Considered
- **OAuth 2.0**: Full implementation requires authorization endpoint, token endpoint, redirect handling—estimated 2-3 days additional work. Deferred to Phase 2.
- **No auth**: Not acceptable; API would be publicly accessible

---

## Research Task 3: System Prompt / Instructions Design

### Decision
Use a structured system prompt with clear sections: Role, Personality, Skills, Grounding Rules, Error Handling, and Conversation Starters.

### Rationale
Custom GPTs have two instruction fields (each ~8000 chars in current GPT Builder). The system prompt must:
1. Establish the educational tutor persona
2. Define when to use each Action
3. Enforce grounding (no hallucination)
4. Configure skill-based behavior switching
5. Handle errors gracefully

### Key Design Patterns
- **Role-first**: Define who the tutor is before what it does
- **Explicit grounding**: "ONLY discuss content from retrieved chapters"
- **Skill routing**: Trigger keywords map to behavioral modes
- **Error recovery**: Specific fallback instructions for each failure mode

### Alternatives Considered
- **Minimal prompt**: Risk of inconsistent behavior and hallucination
- **Separate GPTs per skill**: Fragments the user experience

---

## Research Task 4: Conversation Starters

### Decision
Provide 4 conversation starters that map to primary user journeys.

### Starters
1. "What will I learn in this course?" → Triggers content exploration
2. "Quiz me on what I've learned" → Triggers quiz-master skill
3. "How am I doing so far?" → Triggers progress-motivator skill
4. "Explain [concept] to me" → Triggers concept-explainer skill

### Rationale
Conversation starters reduce friction for new users and demonstrate the app's capabilities immediately. Four starters cover the four primary user stories.

---

## Research Task 5: Skill Definition Format

### Decision
Skills are already defined as SKILL.md files in `specs/007-chatgpt-app-integration/skills/`. They will be embedded into the system prompt as behavioral modes.

### Existing Skills
| Skill | File | Triggers |
|-------|------|----------|
| concept-explainer | `concept-explainer.SKILL.md` | "explain", "what is", "how does" |
| quiz-master | `quiz-master.SKILL.md` | "quiz me", "test me", "practice" |
| socratic-tutor | `socratic-tutor.SKILL.md` | "I'm stuck", "help me think" |
| progress-motivator | `progress-motivator.SKILL.md` | "my progress", "how am I doing" |

### Integration Approach
Skills are NOT separate code modules—they are behavioral instructions embedded in the system prompt. ChatGPT naturally routes to the appropriate skill based on trigger keywords in user messages.

---

## Research Task 6: Testing Strategy for ChatGPT App

### Decision
Test the integration at three levels: unit tests for any new backend middleware/endpoints, contract tests for the OpenAPI schema validity, and manual conversation testing with a test matrix.

### Rationale
- ChatGPT App configuration is mostly static files (manifest, schema, prompt)—no runtime code to unit test
- The OpenAPI schema must be validated against the actual API contracts
- Conversation flows must be tested manually (or with GPT evaluation) since ChatGPT behavior is non-deterministic
- Backend changes (API key middleware, CORS updates) follow standard TDD

### Test Matrix
| Test Type | What | How |
|-----------|------|-----|
| Contract | OpenAPI schema matches backend | pytest: parse schema, validate against actual endpoints |
| Unit | API key auth middleware | pytest: valid/invalid/missing key |
| Unit | CORS configuration | pytest: ChatGPT domains allowed |
| Integration | Schema serves from backend | httpx: GET /openapi.json validates |
| Manual | Conversation flows | Test matrix with 6 user stories |

---

## Unresolved Items

None. All NEEDS CLARIFICATION items resolved.
