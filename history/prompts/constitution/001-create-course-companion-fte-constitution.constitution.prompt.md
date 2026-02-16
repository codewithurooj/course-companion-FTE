---
id: 001
title: Create Course Companion FTE Constitution
stage: constitution
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20251101
feature: none
branch: 002-platinum-tier
user: pc1
command: /sp.constitution
labels: ["constitution", "hackathon", "course-companion", "digital-fte", "zero-backend-llm"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
  - .specify/memory/constitution.md
tests:
  - null
---

## Prompt

Read pdf file in my current directory write constitution for this project according to project requirements

## Response snapshot

Created the Course Companion FTE Constitution (v1.0.0) based on the Panaversity Agent Factory Hackathon IV document. The constitution establishes 8 core principles:

1. **Zero-Backend-LLM Default** - Phase 1 backend performs ZERO LLM calls (disqualification for violations)
2. **Selective Hybrid Intelligence** - Phase 2+ hybrid features must be feature-scoped, user-initiated, premium-gated, and cost-tracked
3. **Dual Frontend Architecture** - ChatGPT App + Web App with shared backend
4. **Deterministic Backend** - Phase 1 limited to Content, Navigation, Quiz, Progress, Search, and Access Control APIs
5. **Spec-Driven Development** - All features defined through spec.md, plan.md, tasks.md
6. **Agent Skills Architecture** - Educational behaviors encoded as SKILL.md files
7. **Freemium Monetization Model** - Free/Premium/Pro/Team tiers
8. **Cost Efficiency** - All features must be cost-justified

Technical standards, development workflow, and governance sections also created to align with hackathon requirements.

## Outcome

- Impact: Foundation established for Course Companion FTE development
- Tests: N/A (constitution document)
- Files: .specify/memory/constitution.md created
- Next prompts: /sp.specify for feature specs, /sp.plan for implementation planning
- Reflection: Constitution captures key hackathon constraints including Zero-Backend-LLM mandate and three-phase architecture

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): N/A
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Validate constitution against actual implementation as features are built
