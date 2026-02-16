---
id: 002
title: ChatGPT App Integration Plan
stage: plan
date: 2026-02-08
surface: agent
model: claude-opus-4-6
feature: 007-chatgpt-app-integration
branch: 007-chatgpt-app-integration
user: pc1
command: /sp.plan
labels: ["chatgpt", "integration", "plan", "actions", "custom-gpt"]
links:
  spec: specs/007-chatgpt-app-integration/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/007-chatgpt-app-integration/plan.md
  - specs/007-chatgpt-app-integration/research.md
  - specs/007-chatgpt-app-integration/data-model.md
  - specs/007-chatgpt-app-integration/quickstart.md
  - specs/007-chatgpt-app-integration/contracts/chatgpt-openapi.yaml
  - specs/007-chatgpt-app-integration/contracts/system-prompt.md
tests:
  - None (planning phase)
---

## Prompt

007-chatgpt-app-integration spec at this location in my current project C:\Users\pc1\Desktop\course-companion-FTE\specs\007-chatgpt-app-integration

## Response snapshot

Generated full implementation plan for ChatGPT App Integration feature (007). Created 6 artifacts:

1. **plan.md** — Implementation plan with 3 phases (Backend Changes, ChatGPT App Config, Testing), 4 design decisions (API Key vs OAuth, hand-crafted schema, user identity via headers, skill embedding), and constitution check (all 9 gates PASS).

2. **research.md** — 6 research tasks covering: Custom GPT Actions format (OpenAPI 3.1.0, 30 ops max, 300-char descriptions), authentication (API Key for Phase 1), system prompt design, conversation starters, skill embedding, and testing strategy.

3. **data-model.md** — No new database entities. Only additions: API key env var, ChatGPT-specific error schema wrapper.

4. **contracts/chatgpt-openapi.yaml** — Complete OpenAPI 3.1.0 schema with 8 operations: getChapterContent, getNextChapter, getChapterQuiz, submitQuiz, getUserProgress, getUserStreak, searchContent, checkAccess.

5. **contracts/system-prompt.md** — Full system prompt with tutor persona, 4 skills (concept-explainer, quiz-master, socratic-tutor, progress-motivator), grounding rules, and error handling.

6. **quickstart.md** — Setup guide with prerequisites, 6 setup steps, and 9-scenario test matrix.

## Outcome

- ✅ Impact: Full plan generated; ready for /sp.tasks
- 🧪 Tests: No tests run (planning phase)
- 📁 Files: 6 files created in specs/007-chatgpt-app-integration/
- 🔁 Next prompts: /sp.tasks to generate implementation tasks, then /sp.implement for TDD execution
- 🧠 Reflection: Feature is lightweight on backend (1 middleware + 1 endpoint + config) but heavy on configuration artifacts (manifest, schema, prompt, skills). Testing strategy must include manual conversation validation since ChatGPT behavior is non-deterministic.

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A (planning)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Validate OpenAPI schema by importing into GPT Builder to catch any format issues early
