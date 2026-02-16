# Skill & Subagent Registry

This registry maps task patterns to the appropriate skills and subagents for automatic invocation.

## Quick Reference

```
Task mentions "FastAPI" → Use fastapi-sqlmodel skill
Task mentions "Next.js" → Use nextjs-betterauth skill
Task mentions "Helm chart" → Use helm-chart-builder skill
Task mentions "Kafka consumer" → Use microservice-scaffolder agent
Task mentions "Dapr" → Use dapr-generator agent
Task mentions "database migration" → Use db-migrator agent
Task mentions "AI agent" → Use agent-orchestrator agent
Task mentions "MCP server" → Use mcp-server-creator skill
Task mentions "create skill" → Use skill-creator skill
Task mentions "production skill" → Use skill-creator-pro skill
Task mentions "validate skill" → Use skill-validator skill
Task mentions "test" → Use testing-agent or nl-test-generator agent
Task mentions "API design" → Use stateless-api-designer agent
Task mentions "deploy backend" → Use render-backend-deploy agent
Task mentions "deploy frontend" → Use vercel-frontend-deploy agent
Task mentions "conversation" → Use conversation-manager skill
Task mentions "JWT" or "auth" → Use jwt-validator skill
```

---

## Skills (`.claude/skills/`)

### 1. fastapi-sqlmodel
**Path:** `.claude/skills/fastapi-sqlmodel.md`
**Triggers:** `FastAPI`, `backend`, `routes`, `endpoints`, `API`, `SQLModel`, `CRUD`
**Generates:**
- `backend/src/api/{resource}.py`
- `backend/src/models/{resource}.py`
- `backend/src/services/{resource}.py`
- `backend/tests/test_{resource}.py`

### 2. nextjs-betterauth
**Path:** `.claude/skills/nextjs-betterauth.md`
**Triggers:** `Next.js`, `frontend`, `React`, `components`, `pages`, `dashboard`, `UI`
**Generates:**
- `frontend/app/{page}/page.tsx`
- `frontend/components/{component}.tsx`
- `frontend/lib/api/{resource}.ts`
- `frontend/lib/auth.ts`

### 3. helm-chart-builder
**Path:** `.claude/skills/helm-chart-builder.md`
**Triggers:** `Helm`, `chart`, `Kubernetes`, `K8s`, `deployment`, `values.yaml`
**Generates:**
- `charts/{name}/Chart.yaml`
- `charts/{name}/values.yaml`
- `charts/{name}/templates/*.yaml`

### 4. dockerfile-generator
**Path:** `.claude/skills/dockerfile-generator.md`
**Triggers:** `Dockerfile`, `container`, `image`, `Docker`, `containerize`
**Generates:**
- `{service}/Dockerfile`
- `{service}/.dockerignore`

### 5. monorepo-structure
**Path:** `.claude/skills/monorepo-structure.md`
**Triggers:** `project structure`, `monorepo`, `initialize`, `scaffold`
**Generates:**
- Project directory structure
- Base configuration files

### 6. mcp-server-creator
**Path:** `.claude/skills/mcp-server-creator/SKILL.md`
**Triggers:** `MCP`, `Model Context Protocol`, `tool server`, `context server`
**Generates:**
- MCP server implementation
- Tool definitions
- Transport configuration

### 7. skill-creator
**Path:** `.claude/skills/skill-creator/SKILL.md`
**Triggers:** `create skill`, `new skill`, `build skill`, `skill development`
**Purpose:** Guide for creating effective skills that extend Claude's capabilities with specialized knowledge, workflows, or tool integrations
**Generates:**
- SKILL.md with proper frontmatter
- `scripts/` directory for executable code
- `references/` directory for documentation
- `assets/` directory for templates/resources
- Packaged `.skill` distribution file

### 8. skill-creator-pro
**Path:** `.claude/skills/skill-creator-pro/SKILL.md`
**Triggers:** `production skill`, `pro skill`, `domain skill`, `advanced skill creation`, `improve skill`
**Purpose:** Creates production-grade, reusable skills with automatic domain discovery from codebase, conversation, and authentic sources
**Generates:**
- Production-quality SKILL.md (<500 lines)
- Domain expertise in `references/` (structured per domain needs)
- Type-aware skills (Builder, Guide, Automation, Analyzer, Validator)
- Scripts for deterministic procedures
- Assets for templates/boilerplate

### 9. skill-validator
**Path:** `.claude/skills/skill-validator/SKILL.md`
**Triggers:** `validate skill`, `skill review`, `skill audit`, `skill quality`, `check skill`
**Purpose:** Validates skills against production-level criteria with 9-category scoring
**Generates:**
- Validation report with scores (0-100)
- Category-by-category assessment (Structure, Content, User Interaction, Documentation, Domain Standards, Technical Robustness, Maintainability, Zero-Shot Implementation, Reusability)
- Improvement recommendations
- Quality rating (Production/Good/Adequate/Developing/Incomplete)

### 10. conversation-manager
**Path:** `.claude/skills/conversation-manager.md`
**Triggers:** `conversation`, `chat history`, `message context`, `chat flow`
**Purpose:** Manage conversation state and context for educational tutoring
**Generates:**
- Conversation handling logic
- Context management patterns

### 11. jwt-validator
**Path:** `.claude/skills/jwt-validator.md`
**Triggers:** `JWT`, `authentication`, `token`, `auth`, `access control`
**Purpose:** Validate JWT tokens and handle authentication
**Generates:**
- JWT validation middleware
- Auth patterns

### 12. spec-writer
**Path:** `.claude/skills/spec-writer.md`
**Triggers:** `specification`, `spec`, `requirements`, `feature spec`
**Purpose:** Write well-structured feature specifications
**Generates:**
- Feature specifications in `specs/{feature}/spec.md`

---

## Subagents (`.claude/agents/`)

### 1. agent-orchestrator
**Path:** `.claude/agents/agent-orchestrator/agent.md`
**Triggers:** `AI agent`, `orchestrator`, `OpenAI SDK`, `tool calling`, `agent workflow`
**Purpose:** Design multi-agent systems with handoffs and tool calling
**Output:** Agent architecture, tool definitions, workflow diagrams

### 2. microservice-scaffolder
**Path:** `.claude/agents/microservice-scaffolder/agent.md`
**Triggers:** `Kafka consumer`, `microservice`, `event-driven`, `pub/sub service`
**Purpose:** Generate complete Kafka consumer microservices
**Output:** Full service with Dockerfile, Helm chart, tests

### 3. dapr-generator
**Path:** `.claude/agents/dapr-generator/agent.md`
**Triggers:** `Dapr`, `state store`, `pubsub component`, `secrets component`, `binding`
**Purpose:** Generate Dapr component configurations
**Output:** YAML component files for Dapr sidecar

### 4. db-migrator
**Path:** `.claude/agents/db-migrator/agent.md`
**Triggers:** `database`, `migration`, `schema`, `ALTER TABLE`, `new column`, `PostgreSQL`
**Purpose:** Generate safe database migrations
**Output:** Migration scripts, rollback scripts, SQLModel updates

### 5. helm-updater
**Path:** `.claude/agents/helm-updater/agent.md`
**Triggers:** `helm upgrade`, `add env var`, `update values`, `chart update`
**Purpose:** Incrementally update existing Helm charts
**Output:** Updated values.yaml, deployment.yaml changes

### 6. testing-agent
**Path:** `.claude/agents/testing-agent/README.md`
**Triggers:** `E2E test`, `integration test`, `test suite`, `automated testing`, `TDD`
**Purpose:** Design and execute comprehensive test suites
**Output:** Test specifications, test scripts, test reports

### 7. stateless-api-designer
**Path:** `.claude/agents/stateless-api-designer/agent.md`
**Triggers:** `API design`, `REST contract`, `OpenAPI`, `API specification`, `deterministic API`
**Purpose:** Design RESTful API contracts (Zero-Backend-LLM compliant)
**Output:** OpenAPI specs, endpoint documentation

### 8. nl-test-generator
**Path:** `.claude/agents/nl-test-generator/agent.md`
**Triggers:** `Given-When-Then`, `BDD`, `test scenarios`, `acceptance criteria`, `test from spec`
**Purpose:** Convert natural language to test specifications
**Output:** Test specs in Given-When-Then format

### 9. mcp-builder
**Path:** `.claude/agents/mcp-builder/agent.md`
**Triggers:** `MCP tool`, `tool interface`, `context protocol design`
**Purpose:** Design MCP tool interfaces
**Output:** Tool specifications, parameter schemas

### 10. ui-ux-agent
**Path:** `.claude/agents/ui-ux-agent.md`
**Triggers:** `UI design`, `UX`, `user interface`, `component design`
**Purpose:** UI/UX design guidance
**Output:** Design recommendations, component patterns

### 11. render-backend-deploy
**Path:** `.claude/agents/render-backend-deploy.md`
**Triggers:** `deploy backend`, `Render`, `backend deployment`, `production backend`
**Purpose:** Deploy FastAPI backend to Render
**Output:** render.yaml, deployment configuration

### 12. vercel-frontend-deploy
**Path:** `.claude/agents/vercel-frontend-deploy.md`
**Triggers:** `deploy frontend`, `Vercel`, `frontend deployment`, `production frontend`
**Purpose:** Deploy Next.js frontend to Vercel
**Output:** vercel.json, deployment configuration

---

## Course Companion FTE Project Mapping

| Component | Primary Skill/Agent | Secondary | Phase |
|-----------|---------------------|-----------|-------|
| **Chapter API** | fastapi-sqlmodel | stateless-api-designer | 1 |
| **Quiz API** | fastapi-sqlmodel | testing-agent | 1 |
| **Progress API** | fastapi-sqlmodel | db-migrator | 1 |
| **Search API** | fastapi-sqlmodel | - | 1 |
| **Access Control** | jwt-validator | fastapi-sqlmodel | 1 |
| **Test Suite** | testing-agent | nl-test-generator | 1 |
| **ChatGPT App Skills** | conversation-manager | agent-orchestrator | 1 |
| **Backend Deployment** | render-backend-deploy | dockerfile-generator | 1 |
| **Database Schema** | db-migrator | - | 1 |
| **Web Dashboard** | nextjs-betterauth | ui-ux-agent | 3 |
| **Frontend Deploy** | vercel-frontend-deploy | - | 3 |
| **Adaptive Learning** | agent-orchestrator | mcp-builder | 2 |
| **LLM Assessments** | agent-orchestrator | - | 2 |

---

## Usage in Commands

### In `/sp.implement`:
```python
# Pseudo-code for skill detection
def detect_skill(task_description):
    patterns = {
        'fastapi-sqlmodel': ['FastAPI', 'backend', 'routes', 'API', 'endpoint'],
        'nextjs-betterauth': ['Next.js', 'frontend', 'React', 'dashboard'],
        'helm-chart-builder': ['Helm', 'chart', 'K8s', 'deployment'],
        'testing-agent': ['test', 'TDD', 'E2E', 'integration test'],
        'nl-test-generator': ['Given-When-Then', 'BDD', 'acceptance criteria'],
        'stateless-api-designer': ['API design', 'OpenAPI', 'REST contract'],
        'db-migrator': ['migration', 'schema', 'database', 'PostgreSQL'],
        'agent-orchestrator': ['AI agent', 'orchestrator', 'workflow'],
        'render-backend-deploy': ['deploy backend', 'Render', 'production'],
        'vercel-frontend-deploy': ['deploy frontend', 'Vercel'],
        'conversation-manager': ['conversation', 'chat', 'tutor'],
        'jwt-validator': ['JWT', 'auth', 'token', 'access control'],
        'skill-creator': ['create skill', 'new skill', 'build skill'],
        'skill-creator-pro': ['production skill', 'pro skill', 'domain skill'],
        'skill-validator': ['validate skill', 'skill review', 'check skill'],
    }

    for skill, keywords in patterns.items():
        if any(kw.lower() in task_description.lower() for kw in keywords):
            return skill
    return 'default'
```

### Manual Override in tasks.md:
```markdown
- [ ] T-005: Create chapter service [SKILL: fastapi-sqlmodel]
- [ ] T-006: Write E2E tests for quiz API [AGENT: testing-agent]
- [ ] T-007: Design progress tracking schema [AGENT: db-migrator]
```

---

## TDD Workflow Integration

For Course Companion FTE's mandatory TDD workflow:

1. **RED Phase** → `nl-test-generator` converts spec to failing tests
2. **GREEN Phase** → `fastapi-sqlmodel` or `nextjs-betterauth` implements code
3. **REFACTOR Phase** → Manual review, `testing-agent` validates coverage

---

## Adding New Skills

1. Create skill file in `.claude/skills/{name}.md`
2. Add entry to this registry
3. Update pattern matching in `/sp.implement`

## Adding New Subagents

1. Create agent folder in `.claude/agents/{name}/`
2. Add `agent.md` with role and instructions
3. Add entry to this registry
4. Update pattern matching in `/sp.implement`
