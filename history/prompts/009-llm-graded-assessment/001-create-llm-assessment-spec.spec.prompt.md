---
id: 001
title: Create LLM Assessment Specification
stage: spec
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20251101
feature: 009-llm-graded-assessment
branch: 009-llm-graded-assessment
user: pc1
command: /sp.specify
labels: ["phase-2", "premium", "llm-grading", "assessment", "cost-tracking"]
links:
  spec: specs/009-llm-graded-assessment/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/009-llm-graded-assessment/spec.md
  - specs/009-llm-graded-assessment/checklists/requirements.md
tests:
  - N/A (specification phase)
---

## Prompt

write specification in my current directory at this location C:\Users\pc1\Desktop\course-companion-FTE\specs and number it as 009  Create the LLM-Graded Assessment feature for Course Companion FTE Phase 2:

  REQUIREMENTS:
  - Premium-gated (Pro tier and above only)
  - User-initiated (student explicitly requests LLM evaluation)
  - Evaluate free-form written answers that rule-based grading cannot handle
  - POST /premium/assess - Submit free-form answer for LLM grading
  - Request: question, student_answer, rubric, max_points
  - Uses Claude Sonnet to evaluate reasoning and provide feedback
  - Response: score, feedback, strengths, areas_to_improve, model_answer

  COST TRACKING:
  - ~1,500 tokens per assessment = ~$0.014 per request
  - Log all assessments with cost
  - Rate limiting: max 10 LLM assessments per day for Pro users

  ISOLATION:
  - Under /premium/* router
  - Does not affect Phase 1 rule-based quiz grading
  - Fallback to rule-based if LLM fails

  Justify: Rule-based grading cannot evaluate reasoning, explanations, or code logic.

## Response snapshot

Created comprehensive feature specification for LLM-Graded Assessment (009-llm-graded-assessment):

**Key deliverables:**
1. Created spec.md with 5 prioritized user stories covering core assessment, premium gating, rate limiting, fallback mechanism, and cost tracking
2. Defined 13 functional requirements (FR-001 to FR-013)
3. Established 7 measurable success criteria (SC-001 to SC-007)
4. Documented edge cases, assumptions, constraints, and dependencies
5. Created requirements checklist validating spec completeness

**Branch created:** 009-llm-graded-assessment
**Spec path:** specs/009-llm-graded-assessment/spec.md
**Checklist path:** specs/009-llm-graded-assessment/checklists/requirements.md

Specification passes all quality validation checks and is ready for planning.

## Outcome

- ✅ Impact: Created Phase 2 premium feature specification enabling LLM-based evaluation of free-form answers
- 🧪 Tests: N/A - specification phase (tests defined in requirements for implementation)
- 📁 Files: 2 files created (spec.md, requirements.md checklist)
- 🔁 Next prompts: /sp.plan to create architecture plan, /sp.tasks to generate implementation tasks
- 🧠 Reflection: User provided exceptionally detailed requirements including endpoint, schemas, cost calculations, and rate limits - minimal inference required

## Evaluation notes (flywheel)

- Failure modes observed: Script failed with parameter binding but branch was created; recovered with manual directory/file creation
- Graders run and results (PASS/FAIL): Spec quality checklist PASS (16/16 items)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A - standard spec creation flow
