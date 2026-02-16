# Data Model: Rule-Based Quiz System

**Feature**: 004-rule-based-quiz
**Date**: 2026-02-05
**Status**: Complete

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Rule-Based Quiz Data Model                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌──────────────┐     ┌──────────────┐     ┌──────────────────┐            │
│   │   Chapter    │────▶│     Quiz     │◀────│   QuizAttempt    │            │
│   │   (1:1)      │     │  (questions) │     │     (N:1)        │            │
│   └──────────────┘     └──────────────┘     └──────────────────┘            │
│                               │                      │                       │
│                               │                      │                       │
│                               ▼                      ▼                       │
│   ┌─────────────────────────────────────────────────────────────────┐       │
│   │                    Question Types (JSONB)                        │       │
│   │  • multiple_choice: options[] + correct_answer (option id)       │       │
│   │  • true_false: correct_answer (boolean)                          │       │
│   │  • fill_in_blank: correct_answer (string, case-insensitive)      │       │
│   └─────────────────────────────────────────────────────────────────┘       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Entity: Quiz (Enhanced from 001)

Represents an assessment tied to a chapter. Extended with question type support.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Unique identifier |
| `chapter_id` | UUID | FK (chapters.id), Unique | Parent chapter (1:1) |
| `title` | String(200) | Not Null | Quiz title |
| `questions` | JSONB | Not Null | Array of question objects |
| `passing_score` | Integer | Default: 70 | Minimum % to pass (0-100) |
| `created_at` | DateTime | Auto-gen | Creation time |
| `updated_at` | DateTime | Auto-update | Last modification |

### Question Types Enum

```python
from enum import Enum

class QuestionType(str, Enum):
    MULTIPLE_CHOICE = "multiple_choice"
    TRUE_FALSE = "true_false"
    FILL_IN_BLANK = "fill_in_blank"
```

### Question Schema (JSONB)

```python
from pydantic import BaseModel, Field
from typing import Literal, Union

class QuestionOption(BaseModel):
    """Option for multiple choice questions."""
    id: str = Field(..., description="Option identifier (a, b, c, d)")
    text: str = Field(..., description="Option text")

class MultipleChoiceQuestion(BaseModel):
    """Multiple choice question with 2-6 options."""
    id: str = Field(..., description="Unique question ID within quiz (e.g., 'q1')")
    question_type: Literal["multiple_choice"]
    prompt: str = Field(..., description="Question text")
    options: list[QuestionOption] = Field(..., min_length=2, max_length=6)
    correct_answer: str = Field(..., description="Correct option ID (e.g., 'b')")
    explanation: str = Field(..., description="Explanation shown after answer")

class TrueFalseQuestion(BaseModel):
    """True/false question."""
    id: str
    question_type: Literal["true_false"]
    prompt: str
    options: None = None  # True/False are implicit
    correct_answer: bool = Field(..., description="True or False")
    explanation: str

class FillInBlankQuestion(BaseModel):
    """Fill-in-the-blank question with text answer."""
    id: str
    question_type: Literal["fill_in_blank"]
    prompt: str = Field(..., description="Use _____ for blank position")
    options: None = None
    correct_answer: str = Field(..., description="Expected answer (case-insensitive)")
    explanation: str

# Union type for any question
Question = Union[MultipleChoiceQuestion, TrueFalseQuestion, FillInBlankQuestion]
```

### SQLAlchemy Model

```python
from sqlalchemy import String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID

class Quiz(Base):
    __tablename__ = "quizzes"

    chapter_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("chapters.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    questions: Mapped[list] = mapped_column(
        JSONB,
        nullable=False
    )
    passing_score: Mapped[int] = mapped_column(
        Integer,
        default=70,
        nullable=False
    )

    # Relationships
    chapter: Mapped["Chapter"] = relationship(back_populates="quiz")
    attempts: Mapped[list["QuizAttempt"]] = relationship(
        back_populates="quiz",
        cascade="all, delete-orphan"
    )
```

### Validation Rules

- Title: 1-200 characters, required
- Passing Score: Integer 0-100, default 70
- Questions: At least 1 question required
- Each question must have unique ID within quiz
- Multiple choice: 2-6 options, correct_answer must match an option ID

---

## Entity: QuizAttempt (New)

Represents a single submission of a quiz by a user. Supports unlimited retakes per user per quiz.

### Schema

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, auto-gen | Attempt identifier |
| `user_id` | UUID | FK (users.id), Not Null | Who took the quiz |
| `quiz_id` | UUID | FK (quizzes.id), Not Null | Which quiz was taken |
| `submitted_answers` | JSONB | Not Null | Map of question_id → answer |
| `score` | Integer | Not Null | Percentage score (0-100) |
| `passed` | Boolean | Not Null | Whether score >= passing_score |
| `created_at` | DateTime | Auto-gen | When attempt was submitted |

### Submitted Answers Schema (JSONB)

```python
# Example submitted_answers format:
{
    "q1": "b",          # Multiple choice - option ID
    "q2": true,         # True/false - boolean
    "q3": "photosynthesis"  # Fill-in-blank - string
}
```

### SQLAlchemy Model

```python
from sqlalchemy import Integer, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID

class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    user_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    quiz_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    submitted_answers: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )
    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    passed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False
    )

    # Relationships
    user: Mapped["User"] = relationship()
    quiz: Mapped["Quiz"] = relationship(back_populates="attempts")
```

### Validation Rules

- User ID: Must reference existing user
- Quiz ID: Must reference existing quiz
- Score: Integer 0-100
- Passed: Boolean, computed as `score >= quiz.passing_score`
- Submitted Answers: Can be empty (all questions marked wrong)

---

## Pydantic API Schemas

### Quiz Retrieval (GET - No Answers)

```python
class QuestionOptionResponse(BaseModel):
    """Option without correct flag."""
    id: str
    text: str

class QuestionResponse(BaseModel):
    """Question without correct answer (for quiz display)."""
    id: str
    question_type: str
    prompt: str
    options: list[QuestionOptionResponse] | None = None
    # NOTE: correct_answer and explanation are EXCLUDED

class QuizResponse(BaseModel):
    """Quiz for student to take (answers hidden)."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    chapter_id: UUID
    title: str
    passing_score: int
    question_count: int
    questions: list[QuestionResponse]
```

### Quiz Submission (POST)

```python
class QuizSubmission(BaseModel):
    """Student's quiz answers."""
    answers: dict[str, str | bool] = Field(
        ...,
        description="Map of question_id to answer"
    )

    @field_validator("answers")
    @classmethod
    def validate_answers_not_empty(cls, v):
        # Allow empty - will be graded as all wrong
        return v
```

### Quiz Result (POST Response)

```python
class QuestionFeedback(BaseModel):
    """Feedback for a single question."""
    question_id: str
    submitted_answer: str | bool | None
    correct_answer: str | bool
    is_correct: bool
    explanation: str

class QuizResult(BaseModel):
    """Graded quiz result with all feedback."""
    attempt_id: UUID
    quiz_id: UUID
    score: int = Field(..., ge=0, le=100, description="Percentage score")
    passed: bool
    passing_score: int
    total_questions: int
    correct_count: int
    per_question_feedback: list[QuestionFeedback]
```

### Quiz Attempt History

```python
class AttemptSummary(BaseModel):
    """Summary of a past attempt."""
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    score: int
    passed: bool
    created_at: datetime

class AttemptHistoryResponse(BaseModel):
    """User's attempt history for a quiz."""
    quiz_id: UUID
    quiz_title: str
    passing_score: int
    attempts: list[AttemptSummary]
    best_score: int | None
    attempt_count: int
```

---

## Database Migration

### Migration: Create quiz_attempts table

```python
# alembic/versions/xxx_create_quiz_attempts.py

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

def upgrade():
    op.create_table(
        "quiz_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quiz_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("submitted_answers", postgresql.JSONB, nullable=False),
        sa.Column("score", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True),
                  server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["quiz_id"], ["quizzes.id"], ondelete="CASCADE"),
    )

    # Indexes for common queries
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"])
    op.create_index("ix_quiz_attempts_quiz_id", "quiz_attempts", ["quiz_id"])
    op.create_index("ix_quiz_attempts_created_at", "quiz_attempts",
                    ["created_at"], postgresql_using="btree",
                    postgresql_ops={"created_at": "DESC"})

def downgrade():
    op.drop_index("ix_quiz_attempts_created_at")
    op.drop_index("ix_quiz_attempts_quiz_id")
    op.drop_index("ix_quiz_attempts_user_id")
    op.drop_table("quiz_attempts")
```

---

## Indexes Summary

| Table | Index | Columns | Type | Rationale |
|-------|-------|---------|------|-----------|
| quizzes | ix_quizzes_chapter_id | chapter_id | UNIQUE | Chapter→Quiz lookup |
| quiz_attempts | ix_quiz_attempts_user_id | user_id | BTREE | User history queries |
| quiz_attempts | ix_quiz_attempts_quiz_id | quiz_id | BTREE | Quiz attempts queries |
| quiz_attempts | ix_quiz_attempts_created_at | created_at DESC | BTREE | Recent attempts |

---

## Entity Relationships Summary

| Relationship | Type | Cascade | Description |
|--------------|------|---------|-------------|
| Chapter → Quiz | 1:1 | DELETE | Chapter has one optional quiz |
| Quiz → QuizAttempt | 1:N | DELETE | Quiz has many attempts |
| User → QuizAttempt | 1:N | DELETE | User has many attempts |

---

## Example Data

### Sample Quiz (JSONB questions)

```json
{
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "chapter_id": "660e8400-e29b-41d4-a716-446655440001",
    "title": "Python Basics Quiz",
    "passing_score": 70,
    "questions": [
        {
            "id": "q1",
            "question_type": "multiple_choice",
            "prompt": "What keyword is used to define a function in Python?",
            "options": [
                {"id": "a", "text": "function"},
                {"id": "b", "text": "def"},
                {"id": "c", "text": "fn"},
                {"id": "d", "text": "func"}
            ],
            "correct_answer": "b",
            "explanation": "The 'def' keyword is used to define functions in Python."
        },
        {
            "id": "q2",
            "question_type": "true_false",
            "prompt": "Python is a statically typed language.",
            "correct_answer": false,
            "explanation": "Python is dynamically typed - variable types are determined at runtime."
        },
        {
            "id": "q3",
            "question_type": "fill_in_blank",
            "prompt": "To print output in Python, you use the _____ function.",
            "correct_answer": "print",
            "explanation": "The print() function outputs text to the console."
        }
    ]
}
```

### Sample Quiz Attempt

```json
{
    "id": "770e8400-e29b-41d4-a716-446655440002",
    "user_id": "880e8400-e29b-41d4-a716-446655440003",
    "quiz_id": "550e8400-e29b-41d4-a716-446655440000",
    "submitted_answers": {
        "q1": "b",
        "q2": false,
        "q3": "Print"
    },
    "score": 100,
    "passed": true,
    "created_at": "2026-02-05T10:30:00Z"
}
```
