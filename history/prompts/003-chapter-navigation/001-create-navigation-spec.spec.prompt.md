---
id: 001
title: Create Navigation System Spec
stage: spec
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20250114
feature: 003-chapter-navigation
branch: 003-chapter-navigation
user: pc1
command: /sp.specify
labels: ["navigation", "chapter-navigation", "toc", "deterministic"]
links:
  spec: specs/003-chapter-navigation/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-chapter-navigation/spec.md
  - specs/003-chapter-navigation/checklists/requirements.md
tests:
  - null
---

## Prompt

create this spec in my current directory at this location and number it as 003 C:\Users\pc1\Desktop\course-companion-FTE\specs Create the Navigation System for Course Companion FTE including:
  - GET /chapters/{chapter_id}/next - Return next chapter in sequence
  - GET /chapters/{chapter_id}/previous - Return previous chapter
  - GET /courses/{course_id}/toc - Return table of contents with completion status
  - GET /users/{user_id}/current-chapter - Return user's current position
  - Navigation respects chapter ordering and prerequisites
  - Returns chapter metadata (not full content) for efficient loading
  - Include is_locked flag for premium content gating
  All navigation is deterministic - no LLM calls.

## Response snapshot

Created Chapter Navigation System specification with:
- 4 prioritized user stories (P1: next/previous navigation, TOC view; P2: resume learning position)
- 12 functional requirements covering all navigation endpoints
- 4 key entities: ChapterMetadata, TableOfContents, UserPosition, NavigationResponse
- 8 measurable success criteria
- Edge cases for deleted chapters, single-chapter courses, premium changes, reordering
- Dependencies on 002-content-management and auth system documented

Branch created as 003-chapter-navigation per user request.

## Outcome

- Impact: Created complete navigation system specification ready for planning
- Tests: No tests yet (spec phase)
- Files: 2 files created (spec.md, requirements.md checklist)
- Next prompts: /sp.clarify or /sp.plan
- Reflection: Spec emphasizes deterministic navigation with zero LLM calls per Phase 1 architecture

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): All 16 checklist items PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
