---
description: Automatically implement tasks using the appropriate skills and subagents based on task type detection (TDD-compliant)
---

## User Input

```text
$ARGUMENTS
```

You **MUST** consider the user input before proceeding (if not empty).

## Overview

This command extends `/sp.implement` by **automatically detecting task types** and invoking the appropriate skills/subagents for each task. For Course Companion FTE, this follows the **mandatory TDD workflow** (Red-Green-Refactor).

## Skill & Subagent Router

### Detection Rules

When processing each task from `tasks.md`, detect the task type and invoke the corresponding skill/subagent:

| Task Pattern | Detected Type | Skill/Subagent to Use |
|--------------|---------------|----------------------|
| "FastAPI", "backend", "routes", "endpoints", "API" | Backend API | `.claude/skills/fastapi-sqlmodel.md` |
| "Next.js", "frontend", "React", "components", "pages" | Frontend | `.claude/skills/nextjs-betterauth.md` |
| "Helm", "chart", "Kubernetes", "K8s", "deployment" | K8s Deployment | `.claude/skills/helm-chart-builder.md` |
| "database", "migration", "schema", "SQLModel", "table" | Database | `.claude/agents/db-migrator/agent.md` |
| "Kafka", "consumer", "event", "pub/sub", "microservice" | Microservice | `.claude/agents/microservice-scaffolder/agent.md` |
| "Dapr", "state store", "pubsub component" | Dapr Config | `.claude/agents/dapr-generator/agent.md` |
| "MCP", "tool", "server" | MCP Server | `.claude/skills/mcp-server-creator/SKILL.md` |
| "agent", "orchestrator", "AI workflow", "OpenAI SDK" | AI Agent | `.claude/agents/agent-orchestrator/agent.md` |
| "test", "E2E", "integration test", "pytest", "TDD" | Testing | `.claude/agents/testing-agent/README.md` |
| "Given-When-Then", "BDD", "acceptance criteria" | Test Generation | `.claude/agents/nl-test-generator/agent.md` |
| "API design", "contract", "OpenAPI" | API Design | `.claude/agents/stateless-api-designer/agent.md` |
| "Dockerfile", "container", "image" | Containerization | `.claude/skills/dockerfile-generator.md` |
| "values.yaml", "helm upgrade", "annotations" | Helm Update | `.claude/agents/helm-updater/agent.md` |
| "deploy backend", "Render", "production backend" | Backend Deploy | `.claude/agents/render-backend-deploy.md` |
| "deploy frontend", "Vercel", "production frontend" | Frontend Deploy | `.claude/agents/vercel-frontend-deploy.md` |
| "conversation", "chat flow", "tutor" | Conversation | `.claude/skills/conversation-manager.md` |
| "JWT", "auth", "token", "access control" | Authentication | `.claude/skills/jwt-validator.md` |

### TDD Execution Flow (MANDATORY)

```
1. Parse tasks.md → Extract all tasks with [PENDING] status
2. For each task:
   a. Detect task type using pattern matching
   b. **RED PHASE**: Generate failing tests FIRST
      - Use nl-test-generator for acceptance criteria
      - Use testing-agent for test structure
   c. **GREEN PHASE**: Load skill/subagent and implement
      - Write minimum code to pass tests
   d. **REFACTOR PHASE**: Clean up while keeping tests green
   e. Mark task as [DONE] in tasks.md
   f. Create PHR for the task
3. If task type is unknown → use default implementation approach
4. Report progress after each phase
5. Verify 80%+ coverage before marking complete
```

## Outline

### Step 1: Load Context

1. Read feature context:
   - `specs/{feature}/tasks.md` - Task list
   - `specs/{feature}/plan.md` - Architecture and tech stack
   - `specs/{feature}/spec.md` - Requirements
2. Read skill registry:
   - `.claude/skill-registry.md` - For routing rules

### Step 2: Analyze Tasks

For each task in tasks.md:

```markdown
## Task Analysis

| Task ID | Description | Detected Type | Skill/Subagent | TDD Phase |
|---------|-------------|---------------|----------------|-----------|
| T-001   | Write tests for chapter API | Testing | nl-test-generator | RED |
| T-002   | Implement chapter service | Backend API | fastapi-sqlmodel | GREEN |
| T-003   | Refactor chapter module | Backend API | fastapi-sqlmodel | REFACTOR |
```

### Step 3: Execute with TDD Cycle

For each task group (test → implement → refactor):

```markdown
### TDD Cycle: {feature_name}

#### RED PHASE - Write Failing Tests
**Task:** {test_task_id}
**Agent:** nl-test-generator / testing-agent

**Test Files Generated:**
- `backend/tests/unit/test_{resource}.py`
- `backend/tests/integration/test_{resource}_api.py`
- `backend/tests/contract/test_{resource}_contracts.py`

**Test Run Result:** ❌ FAILING (expected)

---

#### GREEN PHASE - Implement Code
**Task:** {impl_task_id}
**Skill:** fastapi-sqlmodel

**Implementation Files:**
- `backend/src/api/{resource}.py`
- `backend/src/models/{resource}.py`
- `backend/src/services/{resource}.py`

**Test Run Result:** ✅ PASSING

---

#### REFACTOR PHASE - Clean Up
**Task:** {refactor_task_id}
**Focus:** Code quality, DRY principles

**Changes:**
- Extracted common patterns
- Added type hints
- Improved naming

**Test Run Result:** ✅ STILL PASSING
**Coverage:** 85%
```

### Step 4: Skill Invocation Examples

#### Backend Task (FastAPI) - Phase 1
```
1. Read `.claude/skills/fastapi-sqlmodel.md`
2. Extract resource name from task (e.g., "chapter", "quiz", "progress")
3. Generate (TDD order):
   - tests/unit/test_{resource}.py (RED)
   - tests/integration/test_{resource}_api.py (RED)
   - models/{resource}.py (GREEN)
   - services/{resource}.py (GREEN)
   - api/{resource}.py (GREEN)
4. Follow Zero-Backend-LLM constraint (Phase 1)
5. Verify tests pass and coverage >= 80%
```

#### Testing Task (TDD Red Phase)
```
1. Read `.claude/agents/nl-test-generator/agent.md`
2. Convert spec acceptance criteria to Given-When-Then
3. Generate:
   - Contract tests (schema validation)
   - Integration tests (API endpoints)
   - Unit tests (business logic)
4. Run tests - MUST FAIL initially
```

#### Frontend Task (Next.js) - Phase 3
```
1. Read `.claude/skills/nextjs-betterauth.md`
2. Extract component/page from task
3. Generate:
   - app/{page}/page.tsx
   - components/{component}.tsx
   - lib/api/{resource}.ts
   - tests/unit/{component}.test.tsx
4. Include Better Auth integration
```

#### Deployment Task (Render Backend)
```
1. Read `.claude/agents/render-backend-deploy.md`
2. Generate:
   - render.yaml
   - Dockerfile (if needed)
   - Environment configuration
3. Verify health endpoint exists
```

### Step 5: Progress Tracking

After each task completion:

1. Update tasks.md: Change `[ ]` to `[x]`
2. Log to console:
   ```
   ✅ T-001: Write tests for chapter API [RED]
      Agent: nl-test-generator
      Files: backend/tests/integration/test_chapters_api.py
      Status: Tests failing (expected)

   ✅ T-002: Implement chapter service [GREEN]
      Skill: fastapi-sqlmodel
      Files: backend/src/api/chapters.py, backend/src/services/chapter.py
      Status: Tests passing
      Coverage: 87%
   ```
3. If task fails, stop and report error
4. If coverage < 80%, flag for additional tests

### Step 6: Completion Report

```markdown
## Implementation Complete

### Summary
- Total Tasks: 12
- Completed: 12
- Failed: 0
- Test Coverage: 85%

### TDD Compliance
| Phase | Tasks | Status |
|-------|-------|--------|
| RED (Tests First) | 4 | ✅ All failing initially |
| GREEN (Implementation) | 4 | ✅ All passing |
| REFACTOR (Clean Up) | 4 | ✅ Still passing |

### Skills Used
| Skill/Agent | Tasks | Files Generated |
|-------------|-------|-----------------|
| fastapi-sqlmodel | 4 | 12 files |
| testing-agent | 4 | 8 test files |
| nl-test-generator | 4 | 12 test specs |
| db-migrator | 1 | 3 files |

### Phase 1 Compliance
- ✅ Zero-Backend-LLM: No LLM calls in backend
- ✅ Deterministic APIs: All endpoints are stateless
- ✅ Test Coverage: 85% (>80% required)

### Next Steps
- Run `/sp.analyze` to verify consistency
- Run full test suite: `pytest backend/tests/ --cov`
- Deploy: Use render-backend-deploy agent
```

## Error Handling

If skill file not found:
```
⚠️ Skill not found: {skill_path}
Falling back to default implementation approach.
```

If task type cannot be detected:
```
⚠️ Unknown task type for: {task_description}
Using general implementation approach.
Please specify skill manually if needed.
```

If tests don't fail in RED phase:
```
⚠️ TDD Violation: Tests passed before implementation!
Review test to ensure it's testing the right thing.
```

If coverage < 80%:
```
⚠️ Coverage below threshold: {coverage}%
Additional tests required before marking complete.
```

## Manual Skill Override

User can specify skill in task description:

```markdown
- [ ] T-005: Create progress service [SKILL: fastapi-sqlmodel]
- [ ] T-006: Write E2E tests [AGENT: testing-agent]
```

This overrides auto-detection.

---

## PHR Creation

As the main request completes, you MUST create and complete a PHR (Prompt History Record).

1) Stage: `green` (implementation)
2) Title: Generate 3-7 word title
3) Route: `history/prompts/<feature-name>/`
4) Create PHR with full PROMPT_TEXT and RESPONSE_TEXT
