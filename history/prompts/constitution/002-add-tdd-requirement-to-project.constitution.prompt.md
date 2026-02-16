---
id: 002
title: Add TDD Requirement to Project
stage: constitution
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20251101
feature: none
branch: 002-platinum-tier
user: pc1
command: user-request
labels: ["tdd", "testing", "constitution", "workflow"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - CLAUDE.md
  - .specify/memory/constitution.md
tests:
  - null
---

## Prompt

i want to use TTD test driven aproach for this project update context with this information also to fllow TDD aproach after building each feature test it

## Response snapshot

Updated both CLAUDE.md and constitution.md to enforce TDD (Test-Driven Development) as a NON-NEGOTIABLE principle.

**Changes to CLAUDE.md**:
- Added comprehensive TDD section with Red-Green-Refactor workflow
- Added Testing Stack table (pytest, Vitest, Playwright)
- Added Test Directory Structure for backend and frontend
- Added TDD Rules (6 non-negotiable rules)
- Added Test Commands for quick reference
- Added Example TDD workflow for Quiz API
- Updated Golden Rules to include TDD as #1 priority
- Updated Quick Reference with test commands

**Changes to Constitution (v1.0.0 → v1.1.0)**:
- Added Principle III: Test-Driven Development (NON-NEGOTIABLE)
- Renumbered principles IV through IX
- Expanded Testing Requirements section with:
  - 80% minimum coverage requirement
  - Testing stack details
  - Test execution order
  - Test commands
- Updated Feature Development Process with TDD workflow diagram
- Added Definition of Done checklist

**Key TDD Rules Established**:
1. Tests MUST be written BEFORE implementation
2. Tests MUST fail before implementation
3. Write only enough code to pass the test
4. Never skip or comment out failing tests
5. Run tests after every code change
6. Maintain minimum 80% test coverage

## Outcome

- Impact: TDD is now a core project principle
- Tests: N/A (documentation update)
- Files: CLAUDE.md, .specify/memory/constitution.md updated
- Next prompts: Begin /sp.specify for first feature with TDD workflow
- Reflection: TDD enforcement ensures quality and prevents regressions throughout development

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Validate TDD workflow during first feature implementation
