# Research: Rule-Based Quiz System

**Feature**: 004-rule-based-quiz
**Date**: 2026-02-05
**Status**: Complete

## Overview

This document captures research findings for implementing the Rule-Based Quiz System with deterministic grading (NO LLM inference). Research focused on: question type schemas, grading algorithms, and quiz attempt persistence patterns.

---

## Research Topic 1: Question Type Schema Design

### Decision
Use discriminated union pattern with `question_type` field to support three question types: `multiple_choice`, `true_false`, and `fill_in_blank`.

### Rationale
- Discriminated unions provide type safety and clear validation rules per type
- Each type has distinct input/output schemas that map cleanly to grading logic
- JSON storage allows flexible question formats while maintaining queryability
- Pattern is well-supported by Pydantic validators and SQLAlchemy JSONB

### Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|------------|------|------|--------------|
| Single generic schema | Simpler model | No type-specific validation, nullable fields | Type safety matters for grading |
| Separate tables per type | Strong typing at DB level | Complex queries, migration overhead | Over-engineered for Phase 1 |
| Inheritance/polymorphic | ORM support | Complex queries, performance | Unnecessary for JSON-stored questions |

### Implementation Details

```python
# Question type discriminator
class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    FILL_IN_BLANK = "fill_in_blank"

# Base question schema
class BaseQuestion(BaseModel):
    id: str  # e.g., "q1", "q2"
    question_type: QuestionType
    prompt: str
    explanation: str

# Type-specific schemas
class MultipleChoiceQuestion(BaseQuestion):
    question_type: Literal["multiple_choice"]
    options: list[QuestionOption]  # ["a", "b", "c", "d"]
    correct_answer: str  # "b"

class TrueFalseQuestion(BaseQuestion):
    question_type: Literal["true_false"]
    options: None = None  # Implicitly True/False
    correct_answer: bool  # True or False

class FillInBlankQuestion(BaseQuestion):
    question_type: Literal["fill_in_blank"]
    options: None = None
    correct_answer: str  # "photosynthesis"
```

---

## Research Topic 2: Deterministic Grading Algorithm

### Decision
Implement pure rule-based grading using exact match comparisons:
- Multiple choice: Exact string match on option identifier
- True/false: Boolean equality
- Fill-in-blank: Case-insensitive, whitespace-trimmed string match

### Rationale
- Determinism is NON-NEGOTIABLE per constitution (Principle I: Zero-Backend-LLM)
- Simple comparison logic is fast, testable, and auditable
- Same inputs always produce same outputs (SC-003 requirement)
- No external dependencies (no LLM API calls)

### Grading Logic

```python
def grade_answer(question: dict, submitted_answer: Any) -> bool:
    """Pure function: grades a single answer deterministically."""
    question_type = question["question_type"]
    correct = question["correct_answer"]

    if question_type == "multiple_choice":
        # Exact match on option ID (e.g., "a", "b", "c")
        return str(submitted_answer).lower() == str(correct).lower()

    elif question_type == "true_false":
        # Boolean comparison
        if isinstance(submitted_answer, bool):
            return submitted_answer == correct
        # Handle string "true"/"false"
        return str(submitted_answer).lower() == str(correct).lower()

    elif question_type == "fill_in_blank":
        # Case-insensitive, whitespace-trimmed match
        submitted = str(submitted_answer).strip().lower()
        expected = str(correct).strip().lower()
        return submitted == expected

    return False  # Unknown type fails
```

### Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|------------|------|------|--------------|
| Fuzzy matching for fill-in-blank | More forgiving | Non-deterministic, edge cases | Violates Zero-LLM principle |
| Partial credit | Better pedagogy | Complex rules, needs LLM | Phase 2+ feature if needed |
| Synonym matching | Accepts variations | Requires dictionary/LLM | Out of scope |

### Performance Considerations
- Grading is O(n) where n = number of questions
- In-memory operation (no DB during grading loop)
- Target: <500ms for 50 questions (SC-002)
- No async needed for pure computation

---

## Research Topic 3: Quiz Attempt Persistence Pattern

### Decision
Create dedicated `quiz_attempts` table to store submission history with:
- Foreign keys to user and quiz
- JSONB for submitted answers (flexible schema)
- Denormalized score/passed fields for fast queries

### Rationale
- Separate table preserves quiz entity integrity
- Multiple attempts per user per quiz allowed (unlimited retakes)
- JSONB answers enable flexible answer format evolution
- Denormalized score enables analytics without recalculation

### Schema Design

```sql
CREATE TABLE quiz_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quiz_id UUID NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
    submitted_answers JSONB NOT NULL,  -- {"q1": "a", "q2": true, "q3": "answer"}
    score INTEGER NOT NULL,            -- Percentage 0-100
    passed BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),

    -- Index for user history queries
    CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_quiz FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
);

CREATE INDEX ix_quiz_attempts_user_id ON quiz_attempts(user_id);
CREATE INDEX ix_quiz_attempts_quiz_id ON quiz_attempts(quiz_id);
CREATE INDEX ix_quiz_attempts_created_at ON quiz_attempts(created_at DESC);
```

### Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
|------------|------|------|--------------|
| Store in Quiz table | Simpler schema | Unbounded growth, poor normalization | Violates DB design principles |
| Separate answer table | Full normalization | Complex queries, over-engineered | JSONB simpler for Phase 1 |
| No persistence | Simpler | Loses progress tracking | Required by FR-008, SC-004 |

### Query Patterns

```python
# Get user's attempts for a quiz (most recent first)
SELECT * FROM quiz_attempts
WHERE user_id = $1 AND quiz_id = $2
ORDER BY created_at DESC;

# Get user's best score for a quiz
SELECT MAX(score) as best_score
FROM quiz_attempts
WHERE user_id = $1 AND quiz_id = $2;

# Get all attempts for progress tracking
SELECT quiz_id, score, passed, created_at
FROM quiz_attempts
WHERE user_id = $1
ORDER BY created_at DESC;
```

---

## Research Topic 4: API Response Design for Quiz Retrieval

### Decision
Return quiz questions WITHOUT correct answers on GET, include correct answers ONLY in graded response.

### Rationale
- Prevents cheating by inspecting network responses
- Follows standard quiz application patterns
- Explanations shown only after submission

### Endpoint Response Patterns

```python
# GET /chapters/{chapter_id}/quiz - Questions WITHOUT answers
{
    "id": "uuid",
    "chapter_id": "uuid",
    "title": "Chapter 1 Quiz",
    "passing_score": 70,
    "questions": [
        {
            "id": "q1",
            "question_type": "multiple_choice",
            "prompt": "What is the capital of France?",
            "options": [
                {"id": "a", "text": "London"},
                {"id": "b", "text": "Paris"},
                {"id": "c", "text": "Berlin"}
            ]
            # NOTE: No correct_answer, no explanation
        }
    ]
}

# POST /quizzes/{quiz_id}/submit - Response WITH answers and feedback
{
    "score": 80,
    "passed": true,
    "attempt_id": "uuid",
    "per_question_feedback": [
        {
            "question_id": "q1",
            "submitted_answer": "b",
            "correct_answer": "b",
            "is_correct": true,
            "explanation": "Paris is the capital of France."
        }
    ]
}
```

---

## Research Topic 5: Error Handling for Edge Cases

### Decision
Implement defensive handling for all edge cases defined in spec.

### Edge Case Matrix

| Scenario | HTTP Status | Response | Implementation |
|----------|------------|----------|----------------|
| Quiz not found | 404 | `{"error": "quiz_not_found", "message": "..."}` | Check quiz exists |
| Chapter has no quiz | 404 | `{"error": "no_quiz_for_chapter", "message": "..."}` | Check quiz for chapter_id |
| Invalid question IDs in submission | 400 | `{"error": "invalid_question_ids", "message": "...", "invalid_ids": [...]}` | Validate against quiz |
| Missing questions in submission | N/A | Grade as incorrect | Default to wrong answer |
| Extra questions in submission | N/A | Ignore | Filter to known question IDs |
| Invalid submission format | 422 | Pydantic validation error | Schema validation |

---

## Conclusions & Next Steps

### Resolved Decisions
1. **Question Type Schema**: Discriminated union with `question_type` field
2. **Grading Algorithm**: Pure rule-based exact match (case-insensitive for fill-in-blank)
3. **Attempt Persistence**: Dedicated `quiz_attempts` table with JSONB answers
4. **API Security**: Correct answers hidden on GET, revealed on submit
5. **Error Handling**: Comprehensive edge case coverage

### Ready for Phase 1: Design
All NEEDS CLARIFICATION items resolved. Proceed with:
- data-model.md: QuizAttempt entity schema
- contracts/openapi.yaml: API specifications
- quickstart.md: Implementation guide
