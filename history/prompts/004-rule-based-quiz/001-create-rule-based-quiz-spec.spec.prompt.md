---
id: 001
title: Create Rule-Based Quiz System Spec
stage: spec
date: 2026-02-04
surface: agent
model: claude-opus-4-5-20251101
feature: 004-rule-based-quiz
branch: 004-rule-based-quiz
user: pc1
command: /sp.specify
labels: ["quiz", "tdd", "phase-1", "deterministic-grading"]
links:
  spec: specs/004-rule-based-quiz/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/004-rule-based-quiz/spec.md
  - specs/004-rule-based-quiz/checklists/requirements.md
tests:
  - null
---

## Prompt

write this spec in my current directory at this location and number it as 004 C:\Users\pc1\Desktop\course-companion-FTE\specs Create the Rule-Based Quiz System for Course Companion FTE including:
  - Quiz model with: id, chapter_id, questions (JSON), passing_score
  - Question types: multiple_choice, true_false, fill_in_blank
  - Each question has: prompt, options, correct_answer, explanation
  - GET /chapters/{chapter_id}/quiz - Get quiz for a chapter
  - POST /quizzes/{quiz_id}/submit - Submit answers and get graded results
  - Grading is purely rule-based (exact match against answer key)
  - Response includes: score, passed, per_question_feedback, correct_answers
  - Store quiz attempts in database for progress tracking
  NO LLM grading - all answers checked against stored answer keys.

## Response snapshot

Created comprehensive spec for Rule-Based Quiz System at `specs/004-rule-based-quiz/spec.md` with:
- 3 prioritized user stories (P1: quiz taking, P2: attempt tracking, P3: question types)
- 11 functional requirements covering Quiz model, API endpoints, grading logic
- 6 success criteria focused on user outcomes
- Key entities: Quiz, Question, QuizAttempt
- Edge cases documented for error handling
- Clear assumptions and out-of-scope items

Quality checklist validated: all items pass.

## Outcome

- ✅ Impact: Created foundational spec for Phase 1 quiz functionality
- 🧪 Tests: None (spec phase - tests come in tasks phase)
- 📁 Files: 2 files created (spec.md, requirements.md checklist)
- 🔁 Next prompts: `/sp.plan` to design implementation, `/sp.tasks` for TDD task generation
- 🧠 Reflection: User provided clear requirements; no clarifications needed due to explicit NO LLM constraint and detailed model specification

## Evaluation notes (flywheel)

- Failure modes observed: None - clear requirements provided
- Graders run and results (PASS/FAIL): Manual checklist validation PASS
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
