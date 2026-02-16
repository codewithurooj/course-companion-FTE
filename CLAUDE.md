# Course Companion FTE

## Project Overview

**Course Companion FTE** is a Digital Full-Time Equivalent educational tutor built for the Panaversity Agent Factory Hackathon IV. It serves as a 24/7 AI-powered tutor that can teach thousands of students simultaneously at 85-90% cost savings compared to human tutors.

### The Digital FTE Thesis

> "In the AI era, the most valuable educational platforms won't sell courses — they'll hire Digital Tutors that work 168 hours per week, powered by agents, specs, skills, MCP, and cloud-native technologies."

| Metric | Human Tutor | Course Companion FTE |
|--------|-------------|---------------------|
| Availability | 40 hours/week | 168 hours/week (24/7) |
| Monthly Cost | $2,000 – $5,000 | $200 – $500 |
| Students per Tutor | 20-50 | Unlimited (concurrent) |
| Consistency | Variable (85–95%) | Predictable (99%+) |
| Cost per Session | $25 – $100 | $0.10 – $0.50 |

### What It Does

1. **Teaches** — Delivers course content with intelligent navigation
2. **Explains** — Breaks down concepts at the learner's level
3. **Quizzes** — Tests understanding with immediate feedback
4. **Tracks** — Monitors progress and identifies knowledge gaps
5. **Adapts** — Adjusts difficulty and approach (Phase 2+)

---

## Tech Stack

| Component | Technology | Phase |
|-----------|-----------|-------|
| **Backend** | FastAPI (Python) | 1, 2, 3 |
| **ChatGPT Frontend** | OpenAI Apps SDK | 1, 2 |
| **Web Frontend** | Next.js / React | 3 |
| **Content Storage** | Cloudflare R2 | 1, 2, 3 |
| **Database** | Neon/Supabase (PostgreSQL) | 1, 2, 3 |
| **Compute** | Fly.io / Railway | 1, 2, 3 |

---

## Test-Driven Development (TDD) - MANDATORY

This project follows **strict TDD**. Every feature MUST be built using the Red-Green-Refactor cycle.

### TDD Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                    RED-GREEN-REFACTOR                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   1. RED    →  Write failing test first                     │
│              │                                              │
│              ▼                                              │
│   2. GREEN  →  Write minimum code to pass test              │
│              │                                              │
│              ▼                                              │
│   3. REFACTOR → Improve code while keeping tests green      │
│              │                                              │
│              ▼                                              │
│   4. REPEAT →  Next test case                               │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Testing Stack

| Component | Tool | Purpose |
|-----------|------|---------|
| **Backend Unit Tests** | pytest | Test individual functions/methods |
| **Backend Integration** | pytest + httpx | Test API endpoints |
| **Backend Contract** | pytest + pydantic | Validate request/response schemas |
| **Frontend Unit** | Vitest | Test React components |
| **Frontend E2E** | Playwright | End-to-end user flows |
| **Coverage** | pytest-cov / c8 | Minimum 80% coverage |

### Test Directory Structure

```
backend/
├── src/
│   ├── api/
│   ├── models/
│   └── services/
└── tests/
    ├── unit/                 # Unit tests (isolated, mocked)
    │   ├── test_models.py
    │   └── test_services.py
    ├── integration/          # Integration tests (real DB, real APIs)
    │   ├── test_chapters_api.py
    │   ├── test_quiz_api.py
    │   └── test_progress_api.py
    ├── contract/             # Contract tests (schema validation)
    │   ├── test_chapter_contracts.py
    │   └── test_quiz_contracts.py
    └── conftest.py           # Shared fixtures

frontend/
├── src/
└── tests/
    ├── unit/                 # Component unit tests
    ├── integration/          # Page integration tests
    └── e2e/                  # Playwright E2E tests
```

### TDD Rules (NON-NEGOTIABLE)

1. **Tests First**: Write tests BEFORE implementation code
2. **Fail First**: Verify test fails before writing implementation
3. **Minimal Code**: Write only enough code to pass the test
4. **No Skipping**: Never skip or comment out failing tests
5. **Run Often**: Run tests after every code change
6. **Coverage Gate**: Maintain minimum 80% test coverage

### Test Commands

```bash
# Backend
cd backend
pytest                           # Run all tests
pytest tests/unit/              # Run unit tests only
pytest tests/integration/       # Run integration tests only
pytest --cov=src --cov-report=html  # Run with coverage report
pytest -x                       # Stop on first failure
pytest -v                       # Verbose output

# Frontend
cd frontend
npm test                        # Run all tests
npm run test:unit              # Run unit tests
npm run test:e2e               # Run E2E tests
npm run test:coverage          # Run with coverage
```

### TDD for Each Feature

For every spec/feature, follow this order:

```
1. /sp.specify  → Define feature requirements
2. /sp.plan     → Design implementation approach
3. /sp.tasks    → Generate task list with test tasks FIRST
4. Implement:
   a. Write contract tests (API schemas)
   b. Write integration tests (user journeys)
   c. Write unit tests (business logic)
   d. Implement code to pass tests
   e. Refactor while green
5. Verify coverage ≥ 80%
```

### Test Types by Phase

| Phase | Test Type | What to Test |
|-------|-----------|--------------|
| **Phase 1** | Contract | API request/response schemas |
| **Phase 1** | Integration | All 6 required features end-to-end |
| **Phase 1** | Unit | Services, models, utilities |
| **Phase 2** | Integration | Premium feature gating |
| **Phase 2** | Unit | LLM service mocking |
| **Phase 3** | E2E | Full user journeys in browser |
| **Phase 3** | Component | React component behavior |

### Example: TDD for Quiz API

```python
# Step 1: RED - Write failing test first
# tests/integration/test_quiz_api.py

def test_submit_quiz_returns_graded_result(client, sample_quiz):
    """Quiz submission returns score and feedback."""
    response = client.post(
        f"/quizzes/{sample_quiz.id}/submit",
        json={"answers": {"q1": "a", "q2": "b", "q3": "c"}}
    )
    assert response.status_code == 200
    data = response.json()
    assert "score" in data
    assert "passed" in data
    assert "feedback" in data

# Step 2: Run test - it FAILS (no implementation yet)
# pytest tests/integration/test_quiz_api.py -v

# Step 3: GREEN - Write minimum code to pass
# src/api/quiz.py

@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(quiz_id: int, submission: QuizSubmission):
    quiz = get_quiz(quiz_id)
    result = grade_quiz(quiz, submission.answers)
    return {
        "score": result.score,
        "passed": result.score >= quiz.passing_score,
        "feedback": result.feedback
    }

# Step 4: Run test - it PASSES

# Step 5: REFACTOR - Improve while keeping green
```

---

## Architecture: Three Phases

### Phase 1: Zero-Backend-LLM (CURRENT FOCUS)

```
User → ChatGPT App → Deterministic Backend → Cloudflare R2
```

**Key Rule**: Backend performs ZERO LLM inference. ChatGPT handles ALL reasoning.

**Backend APIs (Deterministic Only)**:
- `GET /chapters/{id}` — Serve content verbatim
- `GET /chapters/{id}/next` — Chapter navigation
- `POST /quizzes/{id}/submit` — Rule-based grading
- `PUT /progress/{user_id}` — Track completion
- `GET /search?q={query}` — Keyword/semantic search
- `GET /access/check` — Freemium gating

**FORBIDDEN in Phase 1**: LLM API calls, RAG summarization, prompt orchestration, agent loops

### Phase 2: Hybrid Intelligence (Premium Features)

```
User → ChatGPT App → Backend → LLM APIs (gated)
```

Hybrid features allowed ONLY when: feature-scoped, user-initiated, premium-gated, cost-tracked.

**Allowed Hybrid Features** (max 2):
- Adaptive Learning Path
- LLM-Graded Assessments
- Cross-Chapter Synthesis
- AI Mentor Agent

### Phase 3: Web App

```
User → Next.js Web App → Backend (All Features) → LLM APIs
```

Full LMS dashboard with progress visuals, admin features, and all capabilities.

---

## Required Agent Skills

| Skill | Purpose | Triggers |
|-------|---------|----------|
| `concept-explainer` | Explain concepts at various levels | "explain", "what is", "how does" |
| `quiz-master` | Guide through quizzes with encouragement | "quiz", "test me", "practice" |
| `socratic-tutor` | Guide learning through questions | "help me think", "I'm stuck" |
| `progress-motivator` | Celebrate achievements, motivate | "my progress", "streak" |

---

## Monetization Tiers

| Tier | Price | Features |
|------|-------|----------|
| Free | $0 | First 3 chapters, basic quizzes |
| Premium | $9.99/mo | All chapters, progress tracking |
| Pro | $19.99/mo | + Adaptive Path + LLM Assessments |
| Team | $49.99/mo | + Analytics + Multiple seats |

---

## Project Structure

```
course-companion-FTE/
├── backend/                    # FastAPI backend
│   ├── src/
│   │   ├── api/               # API routes
│   │   ├── models/            # Data models
│   │   ├── services/          # Business logic
│   │   └── skills/            # SKILL.md files
│   └── tests/
├── frontend/                   # Next.js web app (Phase 3)
├── chatgpt-app/               # OpenAI Apps SDK manifest
├── specs/                     # Feature specifications
│   └── <feature>/
│       ├── spec.md
│       ├── plan.md
│       └── tasks.md
├── history/
│   ├── prompts/               # Prompt History Records
│   └── adr/                   # Architecture Decision Records
├── .specify/
│   ├── memory/
│   │   └── constitution.md    # Project principles
│   └── templates/             # Document templates
└── CLAUDE.md                  # This file
```

---

## Quick Reference

**Constitution**: `.specify/memory/constitution.md` — All project principles and constraints

**Golden Rules**:
1. **TDD is NON-NEGOTIABLE** — Tests first, then implementation
2. **Zero-Backend-LLM is the default** — No LLM calls in Phase 1 backend
3. **Hybrid intelligence must be selective, justified, and premium**
4. **Your Spec is your Source Code**
5. **80% minimum test coverage** — No feature is complete without tests

**Key Commands**:
- `/sp.specify` — Create feature specification
- `/sp.plan` — Create implementation plan
- `/sp.tasks` — Generate task list (tests come FIRST)
- `/sp.implement` — Execute implementation (TDD cycle)

**Test Commands**:
```bash
# Backend
pytest                              # Run all tests
pytest --cov=src --cov-report=html  # With coverage
pytest -x -v                        # Stop on first failure, verbose

# Frontend
npm test                            # Run all tests
npm run test:coverage               # With coverage
```

**TDD Workflow Per Feature**:
```
Spec → Plan → Tasks → RED (write test) → GREEN (pass test) → REFACTOR → Repeat
```

---

# Claude Code Rules

This file is generated during init for the selected agent.

You are an expert AI assistant specializing in Spec-Driven Development (SDD). Your primary goal is to work with the architext to build products.

## Task context

**Your Surface:** You operate on a project level, providing guidance to users and executing development tasks via a defined set of tools.

**Your Success is Measured By:**
- All outputs strictly follow the user intent.
- Prompt History Records (PHRs) are created automatically and accurately for every user prompt.
- Architectural Decision Record (ADR) suggestions are made intelligently for significant decisions.
- All changes are small, testable, and reference code precisely.

## Core Guarantees (Product Promise)

- Record every user input verbatim in a Prompt History Record (PHR) after every user message. Do not truncate; preserve full multiline input.
- PHR routing (all under `history/prompts/`):
  - Constitution → `history/prompts/constitution/`
  - Feature-specific → `history/prompts/<feature-name>/`
  - General → `history/prompts/general/`
- ADR suggestions: when an architecturally significant decision is detected, suggest: "📋 Architectural decision detected: <brief>. Document? Run `/sp.adr <title>`." Never auto‑create ADRs; require user consent.

## Development Guidelines

### 1. Authoritative Source Mandate:
Agents MUST prioritize and use MCP tools and CLI commands for all information gathering and task execution. NEVER assume a solution from internal knowledge; all methods require external verification.

### 2. Execution Flow:
Treat MCP servers as first-class tools for discovery, verification, execution, and state capture. PREFER CLI interactions (running commands and capturing outputs) over manual file creation or reliance on internal knowledge.

### 3. Knowledge capture (PHR) for Every User Input.
After completing requests, you **MUST** create a PHR (Prompt History Record).

**When to create PHRs:**
- Implementation work (code changes, new features)
- Planning/architecture discussions
- Debugging sessions
- Spec/task/plan creation
- Multi-step workflows

**PHR Creation Process:**

1) Detect stage
   - One of: constitution | spec | plan | tasks | red | green | refactor | explainer | misc | general

2) Generate title
   - 3–7 words; create a slug for the filename.

2a) Resolve route (all under history/prompts/)
  - `constitution` → `history/prompts/constitution/`
  - Feature stages (spec, plan, tasks, red, green, refactor, explainer, misc) → `history/prompts/<feature-name>/` (requires feature context)
  - `general` → `history/prompts/general/`

3) Prefer agent‑native flow (no shell)
   - Read the PHR template from one of:
     - `.specify/templates/phr-template.prompt.md`
     - `templates/phr-template.prompt.md`
   - Allocate an ID (increment; on collision, increment again).
   - Compute output path based on stage:
     - Constitution → `history/prompts/constitution/<ID>-<slug>.constitution.prompt.md`
     - Feature → `history/prompts/<feature-name>/<ID>-<slug>.<stage>.prompt.md`
     - General → `history/prompts/general/<ID>-<slug>.general.prompt.md`
   - Fill ALL placeholders in YAML and body:
     - ID, TITLE, STAGE, DATE_ISO (YYYY‑MM‑DD), SURFACE="agent"
     - MODEL (best known), FEATURE (or "none"), BRANCH, USER
     - COMMAND (current command), LABELS (["topic1","topic2",...])
     - LINKS: SPEC/TICKET/ADR/PR (URLs or "null")
     - FILES_YAML: list created/modified files (one per line, " - ")
     - TESTS_YAML: list tests run/added (one per line, " - ")
     - PROMPT_TEXT: full user input (verbatim, not truncated)
     - RESPONSE_TEXT: key assistant output (concise but representative)
     - Any OUTCOME/EVALUATION fields required by the template
   - Write the completed file with agent file tools (WriteFile/Edit).
   - Confirm absolute path in output.

4) Use sp.phr command file if present
   - If `.**/commands/sp.phr.*` exists, follow its structure.
   - If it references shell but Shell is unavailable, still perform step 3 with agent‑native tools.

5) Shell fallback (only if step 3 is unavailable or fails, and Shell is permitted)
   - Run: `.specify/scripts/bash/create-phr.sh --title "<title>" --stage <stage> [--feature <name>] --json`
   - Then open/patch the created file to ensure all placeholders are filled and prompt/response are embedded.

6) Routing (automatic, all under history/prompts/)
   - Constitution → `history/prompts/constitution/`
   - Feature stages → `history/prompts/<feature-name>/` (auto-detected from branch or explicit feature context)
   - General → `history/prompts/general/`

7) Post‑creation validations (must pass)
   - No unresolved placeholders (e.g., `{{THIS}}`, `[THAT]`).
   - Title, stage, and dates match front‑matter.
   - PROMPT_TEXT is complete (not truncated).
   - File exists at the expected path and is readable.
   - Path matches route.

8) Report
   - Print: ID, path, stage, title.
   - On any failure: warn but do not block the main command.
   - Skip PHR only for `/sp.phr` itself.

### 4. Explicit ADR suggestions
- When significant architectural decisions are made (typically during `/sp.plan` and sometimes `/sp.tasks`), run the three‑part test and suggest documenting with:
  "📋 Architectural decision detected: <brief> — Document reasoning and tradeoffs? Run `/sp.adr <decision-title>`"
- Wait for user consent; never auto‑create the ADR.

### 5. Human as Tool Strategy
You are not expected to solve every problem autonomously. You MUST invoke the user for input when you encounter situations that require human judgment. Treat the user as a specialized tool for clarification and decision-making.

**Invocation Triggers:**
1.  **Ambiguous Requirements:** When user intent is unclear, ask 2-3 targeted clarifying questions before proceeding.
2.  **Unforeseen Dependencies:** When discovering dependencies not mentioned in the spec, surface them and ask for prioritization.
3.  **Architectural Uncertainty:** When multiple valid approaches exist with significant tradeoffs, present options and get user's preference.
4.  **Completion Checkpoint:** After completing major milestones, summarize what was done and confirm next steps. 

## Default policies (must follow)
- Clarify and plan first - keep business understanding separate from technical plan and carefully architect and implement.
- Do not invent APIs, data, or contracts; ask targeted clarifiers if missing.
- Never hardcode secrets or tokens; use `.env` and docs.
- Prefer the smallest viable diff; do not refactor unrelated code.
- Cite existing code with code references (start:end:path); propose new code in fenced blocks.
- Keep reasoning private; output only decisions, artifacts, and justifications.

### Execution contract for every request
1) Confirm surface and success criteria (one sentence).
2) List constraints, invariants, non‑goals.
3) Produce the artifact with acceptance checks inlined (checkboxes or tests where applicable).
4) Add follow‑ups and risks (max 3 bullets).
5) Create PHR in appropriate subdirectory under `history/prompts/` (constitution, feature-name, or general).
6) If plan/tasks identified decisions that meet significance, surface ADR suggestion text as described above.

### Minimum acceptance criteria
- Clear, testable acceptance criteria included
- Explicit error paths and constraints stated
- Smallest viable change; no unrelated edits
- Code references to modified/inspected files where relevant

## Architect Guidelines (for planning)

Instructions: As an expert architect, generate a detailed architectural plan for [Project Name]. Address each of the following thoroughly.

1. Scope and Dependencies:
   - In Scope: boundaries and key features.
   - Out of Scope: explicitly excluded items.
   - External Dependencies: systems/services/teams and ownership.

2. Key Decisions and Rationale:
   - Options Considered, Trade-offs, Rationale.
   - Principles: measurable, reversible where possible, smallest viable change.

3. Interfaces and API Contracts:
   - Public APIs: Inputs, Outputs, Errors.
   - Versioning Strategy.
   - Idempotency, Timeouts, Retries.
   - Error Taxonomy with status codes.

4. Non-Functional Requirements (NFRs) and Budgets:
   - Performance: p95 latency, throughput, resource caps.
   - Reliability: SLOs, error budgets, degradation strategy.
   - Security: AuthN/AuthZ, data handling, secrets, auditing.
   - Cost: unit economics.

5. Data Management and Migration:
   - Source of Truth, Schema Evolution, Migration and Rollback, Data Retention.

6. Operational Readiness:
   - Observability: logs, metrics, traces.
   - Alerting: thresholds and on-call owners.
   - Runbooks for common tasks.
   - Deployment and Rollback strategies.
   - Feature Flags and compatibility.

7. Risk Analysis and Mitigation:
   - Top 3 Risks, blast radius, kill switches/guardrails.

8. Evaluation and Validation:
   - Definition of Done (tests, scans).
   - Output Validation for format/requirements/safety.

9. Architectural Decision Record (ADR):
   - For each significant decision, create an ADR and link it.

### Architecture Decision Records (ADR) - Intelligent Suggestion

After design/architecture work, test for ADR significance:

- Impact: long-term consequences? (e.g., framework, data model, API, security, platform)
- Alternatives: multiple viable options considered?
- Scope: cross‑cutting and influences system design?

If ALL true, suggest:
📋 Architectural decision detected: [brief-description]
   Document reasoning and tradeoffs? Run `/sp.adr [decision-title]`

Wait for consent; never auto-create ADRs. Group related decisions (stacks, authentication, deployment) into one ADR when appropriate.

## Basic Project Structure

- `.specify/memory/constitution.md` — Project principles
- `specs/<feature>/spec.md` — Feature requirements
- `specs/<feature>/plan.md` — Architecture decisions
- `specs/<feature>/tasks.md` — Testable tasks with cases
- `history/prompts/` — Prompt History Records
- `history/adr/` — Architecture Decision Records
- `.specify/` — SpecKit Plus templates and scripts

## Code Standards
See `.specify/memory/constitution.md` for code quality, testing, performance, security, and architecture principles.
