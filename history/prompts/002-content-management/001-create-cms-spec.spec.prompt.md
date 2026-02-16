---
id: 001
title: Create CMS Spec
stage: spec
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20250114
feature: 002-content-management
branch: 002-content-management
user: pc1
command: /sp.specify
labels: ["content-management", "cms", "cloudflare-r2", "api"]
links:
  spec: specs/002-content-management/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-content-management/spec.md
  - specs/002-content-management/checklists/requirements.md
tests:
  - null
---

## Prompt

write this spec in current directory at this location C:\Users\pc1\Desktop\course-companion-FTE\specs Create the Content Management System for Course Companion FTE including:
  - Store course content (markdown/JSON) in Cloudflare R2
  - GET /courses - List all available courses
  - GET /courses/{course_id} - Get course metadata
  - GET /chapters/{chapter_id} - Serve chapter content verbatim (no LLM processing)
  - GET /courses/{course_id}/chapters - List all chapters in a course
  - Content model with: id, course_id, title, content, order, is_premium flag
  - Support for text, code snippets, and media URLs
  - Content versioning support
  Backend serves content exactly as stored - ChatGPT handles explanation.

(User also requested renumbering from 003 to 002)

## Response snapshot

Created feature specification for Content Management System with:
- 5 prioritized user stories (P1: browse courses, view details, read chapters; P2: navigate chapters; P3: versioning)
- 12 functional requirements covering all API endpoints and content handling
- 4 key entities: Course, Chapter, Content, ContentVersion
- 8 measurable success criteria
- Edge cases for R2 availability, large content, broken media, concurrency
- Clear assumptions and out-of-scope items documented

Branch renamed from 003-content-management to 002-content-management per user request.

## Outcome

- Impact: Created complete CMS specification ready for planning phase
- Tests: No tests yet (spec phase)
- Files: 2 files created (spec.md, requirements.md checklist)
- Next prompts: /sp.clarify or /sp.plan
- Reflection: Spec focuses on Phase 1 Zero-Backend-LLM architecture - content served verbatim

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): All checklist items PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
