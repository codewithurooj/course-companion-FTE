# Quickstart: Rule-Based Quiz System

**Feature**: 004-rule-based-quiz
**Date**: 2026-02-05
**Prerequisite**: 001-foundational-infrastructure, 002-content-management

## Overview

This guide provides step-by-step instructions for implementing the Rule-Based Quiz System. Follow the TDD workflow: RED (write failing test) → GREEN (make it pass) → REFACTOR.

---

## Prerequisites

Before starting, ensure:

1. ✅ Backend project structure exists (`backend/src/`, `backend/tests/`)
2. ✅ Database models from 001-foundational-infrastructure are in place
3. ✅ Chapter model from 002-content-management exists
4. ✅ Test framework configured (pytest, httpx, factory-boy)
5. ✅ Database migrations can run successfully

---

## Implementation Order

### Phase 1: Database & Models

```
1. Create quiz_attempts migration
2. Add QuizAttempt SQLAlchemy model
3. Add Quiz relationship to QuizAttempt
4. Verify migrations run successfully
```

### Phase 2: Domain Services

```
1. Create quiz grading service (pure function)
2. Create quiz retrieval service
3. Create attempt persistence service
```

### Phase 3: API Endpoints

```
1. GET /chapters/{chapter_id}/quiz
2. POST /quizzes/{quiz_id}/submit
3. GET /users/{user_id}/quizzes/{quiz_id}/attempts
```

---

## Quick Reference: File Locations

```
backend/
├── src/
│   ├── api/
│   │   ├── __init__.py
│   │   └── quiz.py              # Quiz API routes
│   ├── models/
│   │   ├── __init__.py
│   │   ├── quiz.py              # Quiz model (existing, enhance)
│   │   └── quiz_attempt.py      # NEW: QuizAttempt model
│   ├── schemas/
│   │   └── quiz.py              # NEW: Pydantic schemas
│   └── services/
│       └── quiz_service.py      # NEW: Grading & retrieval logic
├── tests/
│   ├── contract/
│   │   └── test_quiz_contract.py    # Schema validation tests
│   ├── integration/
│   │   └── test_quiz_api.py         # API endpoint tests
│   └── unit/
│       └── test_quiz_service.py     # Grading logic tests
└── alembic/
    └── versions/
        └── xxx_create_quiz_attempts.py  # Migration
```

---

## Step-by-Step Implementation

### Step 1: Create Migration for quiz_attempts

**File**: `alembic/versions/xxx_create_quiz_attempts.py`

```python
"""Create quiz_attempts table

Revision ID: xxx
Revises: previous_revision
Create Date: 2026-02-05
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'xxx'
down_revision = 'previous_revision'
branch_labels = None
depends_on = None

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
    op.create_index("ix_quiz_attempts_user_id", "quiz_attempts", ["user_id"])
    op.create_index("ix_quiz_attempts_quiz_id", "quiz_attempts", ["quiz_id"])

def downgrade():
    op.drop_index("ix_quiz_attempts_quiz_id")
    op.drop_index("ix_quiz_attempts_user_id")
    op.drop_table("quiz_attempts")
```

**Run**: `alembic upgrade head`

---

### Step 2: Create QuizAttempt Model

**File**: `src/models/quiz_attempt.py`

```python
from datetime import datetime
from uuid import UUID

from sqlalchemy import Integer, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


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
    quiz: Mapped["Quiz"] = relationship(back_populates="attempts")
```

---

### Step 3: Create Pydantic Schemas

**File**: `src/schemas/quiz.py`

```python
from datetime import datetime
from uuid import UUID
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# Question/Option Schemas (for responses)
class QuestionOptionResponse(BaseModel):
    id: str
    text: str


class QuestionResponse(BaseModel):
    id: str
    question_type: str
    prompt: str
    options: list[QuestionOptionResponse] | None = None


# Quiz Response (no answers)
class QuizResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    chapter_id: UUID
    title: str
    passing_score: int
    question_count: int
    questions: list[QuestionResponse]


# Quiz Submission
class QuizSubmission(BaseModel):
    answers: dict[str, Any] = Field(
        default_factory=dict,
        description="Map of question_id to answer"
    )


# Question Feedback
class QuestionFeedback(BaseModel):
    question_id: str
    submitted_answer: str | bool | None
    correct_answer: str | bool
    is_correct: bool
    explanation: str


# Quiz Result
class QuizResult(BaseModel):
    attempt_id: UUID
    quiz_id: UUID
    score: int = Field(..., ge=0, le=100)
    passed: bool
    passing_score: int
    total_questions: int
    correct_count: int
    per_question_feedback: list[QuestionFeedback]


# Attempt History
class AttemptSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    quiz_id: UUID
    score: int
    passed: bool
    created_at: datetime


class AttemptHistoryResponse(BaseModel):
    quiz_id: UUID
    quiz_title: str
    passing_score: int
    attempts: list[AttemptSummary]
    best_score: int | None
    attempt_count: int
```

---

### Step 4: Create Grading Service

**File**: `src/services/quiz_service.py`

```python
from typing import Any
from uuid import UUID


def grade_answer(question: dict, submitted_answer: Any) -> bool:
    """
    Grade a single answer deterministically.

    Rules:
    - multiple_choice: Exact match on option ID (case-insensitive)
    - true_false: Boolean equality (handles string "true"/"false")
    - fill_in_blank: Case-insensitive, whitespace-trimmed match
    """
    question_type = question.get("question_type")
    correct = question.get("correct_answer")

    if submitted_answer is None:
        return False

    if question_type == "multiple_choice":
        return str(submitted_answer).lower().strip() == str(correct).lower().strip()

    elif question_type == "true_false":
        if isinstance(submitted_answer, bool):
            return submitted_answer == correct
        # Handle string "true"/"false"
        submitted_str = str(submitted_answer).lower().strip()
        correct_str = str(correct).lower()
        return submitted_str == correct_str

    elif question_type == "fill_in_blank":
        submitted = str(submitted_answer).strip().lower()
        expected = str(correct).strip().lower()
        return submitted == expected

    return False


def grade_quiz(quiz: dict, submitted_answers: dict[str, Any]) -> dict:
    """
    Grade an entire quiz submission.

    Returns dict with: score, passed, correct_count, feedback[]
    """
    questions = quiz.get("questions", [])
    passing_score = quiz.get("passing_score", 70)

    feedback = []
    correct_count = 0

    for question in questions:
        q_id = question["id"]
        submitted = submitted_answers.get(q_id)
        is_correct = grade_answer(question, submitted)

        if is_correct:
            correct_count += 1

        feedback.append({
            "question_id": q_id,
            "submitted_answer": submitted,
            "correct_answer": question["correct_answer"],
            "is_correct": is_correct,
            "explanation": question.get("explanation", "")
        })

    total = len(questions)
    score = round((correct_count / total) * 100) if total > 0 else 0
    passed = score >= passing_score

    return {
        "score": score,
        "passed": passed,
        "passing_score": passing_score,
        "total_questions": total,
        "correct_count": correct_count,
        "per_question_feedback": feedback
    }


def validate_submission_questions(
    quiz_question_ids: set[str],
    submitted_question_ids: set[str]
) -> list[str]:
    """
    Returns list of invalid question IDs in submission.
    Empty list means all submitted IDs are valid.
    """
    return list(submitted_question_ids - quiz_question_ids)
```

---

### Step 5: Create API Routes

**File**: `src/api/quiz.py`

```python
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.quiz import Quiz
from ..models.quiz_attempt import QuizAttempt
from ..schemas.quiz import (
    QuizResponse, QuizSubmission, QuizResult,
    QuestionResponse, QuestionOptionResponse,
    AttemptHistoryResponse, AttemptSummary
)
from ..services.quiz_service import grade_quiz, validate_submission_questions

router = APIRouter(tags=["Quiz"])


def _quiz_to_response(quiz: Quiz) -> QuizResponse:
    """Convert Quiz model to response (hide answers)."""
    questions = []
    for q in quiz.questions:
        options = None
        if q.get("options"):
            options = [
                QuestionOptionResponse(id=opt["id"], text=opt["text"])
                for opt in q["options"]
            ]
        questions.append(QuestionResponse(
            id=q["id"],
            question_type=q["question_type"],
            prompt=q["prompt"],
            options=options
        ))

    return QuizResponse(
        id=quiz.id,
        chapter_id=quiz.chapter_id,
        title=quiz.title,
        passing_score=quiz.passing_score,
        question_count=len(quiz.questions),
        questions=questions
    )


@router.get("/chapters/{chapter_id}/quiz", response_model=QuizResponse)
async def get_chapter_quiz(
    chapter_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get quiz for a chapter (answers hidden)."""
    # Query quiz by chapter_id
    result = await db.execute(
        select(Quiz).where(Quiz.chapter_id == chapter_id)
    )
    quiz = result.scalar_one_or_none()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail={"error": "no_quiz_for_chapter", "message": f"No quiz for chapter {chapter_id}"}
        )

    return _quiz_to_response(quiz)


@router.post("/quizzes/{quiz_id}/submit", response_model=QuizResult)
async def submit_quiz(
    quiz_id: UUID,
    submission: QuizSubmission,
    x_user_id: UUID = Header(..., alias="X-User-ID"),
    db: AsyncSession = Depends(get_db)
):
    """Submit quiz answers for grading."""
    # Get quiz
    result = await db.execute(select(Quiz).where(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail={"error": "quiz_not_found", "message": f"Quiz {quiz_id} not found"}
        )

    # Validate question IDs
    quiz_q_ids = {q["id"] for q in quiz.questions}
    submitted_q_ids = set(submission.answers.keys())
    invalid_ids = validate_submission_questions(quiz_q_ids, submitted_q_ids)

    if invalid_ids:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_question_ids",
                "message": "Submission contains invalid question IDs",
                "details": {"invalid_ids": invalid_ids}
            }
        )

    # Grade quiz (deterministic)
    grading_result = grade_quiz(
        {"questions": quiz.questions, "passing_score": quiz.passing_score},
        submission.answers
    )

    # Persist attempt
    attempt = QuizAttempt(
        user_id=x_user_id,
        quiz_id=quiz_id,
        submitted_answers=submission.answers,
        score=grading_result["score"],
        passed=grading_result["passed"]
    )
    db.add(attempt)
    await db.commit()
    await db.refresh(attempt)

    return QuizResult(
        attempt_id=attempt.id,
        quiz_id=quiz_id,
        **grading_result
    )


@router.get(
    "/users/{user_id}/quizzes/{quiz_id}/attempts",
    response_model=AttemptHistoryResponse
)
async def get_user_quiz_attempts(
    user_id: UUID,
    quiz_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get user's attempt history for a quiz."""
    # Get quiz for title and passing score
    result = await db.execute(select(Quiz).where(Quiz.id == quiz_id))
    quiz = result.scalar_one_or_none()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail={"error": "quiz_not_found", "message": f"Quiz {quiz_id} not found"}
        )

    # Get attempts
    result = await db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user_id, QuizAttempt.quiz_id == quiz_id)
        .order_by(QuizAttempt.created_at.desc())
    )
    attempts = result.scalars().all()

    best_score = max((a.score for a in attempts), default=None)

    return AttemptHistoryResponse(
        quiz_id=quiz_id,
        quiz_title=quiz.title,
        passing_score=quiz.passing_score,
        attempts=[AttemptSummary.model_validate(a) for a in attempts],
        best_score=best_score,
        attempt_count=len(attempts)
    )
```

---

## Test Examples

### Unit Test: Grading Service

**File**: `tests/unit/test_quiz_service.py`

```python
import pytest
from src.services.quiz_service import grade_answer, grade_quiz


class TestGradeAnswer:
    """Unit tests for grade_answer function."""

    def test_multiple_choice_correct(self):
        question = {"question_type": "multiple_choice", "correct_answer": "b"}
        assert grade_answer(question, "b") is True

    def test_multiple_choice_case_insensitive(self):
        question = {"question_type": "multiple_choice", "correct_answer": "B"}
        assert grade_answer(question, "b") is True

    def test_multiple_choice_incorrect(self):
        question = {"question_type": "multiple_choice", "correct_answer": "b"}
        assert grade_answer(question, "a") is False

    def test_true_false_correct_boolean(self):
        question = {"question_type": "true_false", "correct_answer": True}
        assert grade_answer(question, True) is True

    def test_true_false_correct_string(self):
        question = {"question_type": "true_false", "correct_answer": True}
        assert grade_answer(question, "true") is True

    def test_true_false_incorrect(self):
        question = {"question_type": "true_false", "correct_answer": True}
        assert grade_answer(question, False) is False

    def test_fill_in_blank_exact_match(self):
        question = {"question_type": "fill_in_blank", "correct_answer": "print"}
        assert grade_answer(question, "print") is True

    def test_fill_in_blank_case_insensitive(self):
        question = {"question_type": "fill_in_blank", "correct_answer": "print"}
        assert grade_answer(question, "PRINT") is True

    def test_fill_in_blank_trims_whitespace(self):
        question = {"question_type": "fill_in_blank", "correct_answer": "print"}
        assert grade_answer(question, "  print  ") is True

    def test_none_answer_is_incorrect(self):
        question = {"question_type": "multiple_choice", "correct_answer": "b"}
        assert grade_answer(question, None) is False


class TestGradeQuiz:
    """Unit tests for grade_quiz function."""

    @pytest.fixture
    def sample_quiz(self):
        return {
            "passing_score": 70,
            "questions": [
                {"id": "q1", "question_type": "multiple_choice", "correct_answer": "b", "explanation": "Correct is B"},
                {"id": "q2", "question_type": "true_false", "correct_answer": False, "explanation": "It's false"},
                {"id": "q3", "question_type": "fill_in_blank", "correct_answer": "print", "explanation": "Use print()"},
            ]
        }

    def test_perfect_score(self, sample_quiz):
        result = grade_quiz(sample_quiz, {"q1": "b", "q2": False, "q3": "print"})
        assert result["score"] == 100
        assert result["passed"] is True
        assert result["correct_count"] == 3

    def test_failing_score(self, sample_quiz):
        result = grade_quiz(sample_quiz, {"q1": "a", "q2": True, "q3": "wrong"})
        assert result["score"] == 0
        assert result["passed"] is False
        assert result["correct_count"] == 0

    def test_missing_answers_are_wrong(self, sample_quiz):
        result = grade_quiz(sample_quiz, {"q1": "b"})  # Missing q2, q3
        assert result["correct_count"] == 1
        assert result["score"] == 33  # 1/3 = 33%
```

---

### Integration Test: API Endpoints

**File**: `tests/integration/test_quiz_api.py`

```python
import pytest
from httpx import AsyncClient
from uuid import uuid4


@pytest.mark.asyncio
class TestGetChapterQuiz:
    """Integration tests for GET /chapters/{chapter_id}/quiz"""

    async def test_returns_quiz_without_answers(self, client: AsyncClient, chapter_with_quiz):
        response = await client.get(f"/api/v1/chapters/{chapter_with_quiz.id}/quiz")

        assert response.status_code == 200
        data = response.json()
        assert "questions" in data

        # Verify answers are NOT included
        for q in data["questions"]:
            assert "correct_answer" not in q
            assert "explanation" not in q

    async def test_404_when_chapter_has_no_quiz(self, client: AsyncClient, chapter_without_quiz):
        response = await client.get(f"/api/v1/chapters/{chapter_without_quiz.id}/quiz")

        assert response.status_code == 404
        assert response.json()["detail"]["error"] == "no_quiz_for_chapter"


@pytest.mark.asyncio
class TestSubmitQuiz:
    """Integration tests for POST /quizzes/{quiz_id}/submit"""

    async def test_returns_graded_result(self, client: AsyncClient, quiz, user):
        response = await client.post(
            f"/api/v1/quizzes/{quiz.id}/submit",
            json={"answers": {"q1": "b", "q2": False, "q3": "print"}},
            headers={"X-User-ID": str(user.id)}
        )

        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert "passed" in data
        assert "per_question_feedback" in data
        assert "attempt_id" in data

    async def test_stores_attempt(self, client: AsyncClient, quiz, user, db):
        response = await client.post(
            f"/api/v1/quizzes/{quiz.id}/submit",
            json={"answers": {"q1": "b"}},
            headers={"X-User-ID": str(user.id)}
        )

        assert response.status_code == 200
        attempt_id = response.json()["attempt_id"]

        # Verify persisted
        from src.models.quiz_attempt import QuizAttempt
        attempt = await db.get(QuizAttempt, attempt_id)
        assert attempt is not None
        assert attempt.user_id == user.id

    async def test_400_for_invalid_question_ids(self, client: AsyncClient, quiz, user):
        response = await client.post(
            f"/api/v1/quizzes/{quiz.id}/submit",
            json={"answers": {"q1": "b", "invalid_q": "x"}},
            headers={"X-User-ID": str(user.id)}
        )

        assert response.status_code == 400
        assert "invalid_question_ids" in response.json()["detail"]["error"]
```

---

## Environment Variables

```bash
# .env (add to existing)

# No new environment variables required for quiz feature
# Uses existing DATABASE_URL and authentication configuration
```

---

## Verification Checklist

After implementation, verify:

- [ ] `alembic upgrade head` runs successfully
- [ ] `pytest tests/unit/test_quiz_service.py` passes
- [ ] `pytest tests/integration/test_quiz_api.py` passes
- [ ] `pytest tests/contract/test_quiz_contract.py` passes
- [ ] Coverage ≥ 80% for quiz module
- [ ] GET /chapters/{id}/quiz returns quiz without answers
- [ ] POST /quizzes/{id}/submit grades and returns result
- [ ] Quiz attempts are persisted in database
- [ ] Zero LLM calls (verify no imports from LLM libraries)

---

## Common Issues

### Issue: "relation quiz_attempts does not exist"
**Solution**: Run `alembic upgrade head`

### Issue: 422 Validation Error on submit
**Solution**: Ensure `X-User-ID` header is a valid UUID

### Issue: Grading returns unexpected results
**Solution**: Verify question_type matches grading logic (case-sensitive enum)

---

## Next Steps

After completing implementation:

1. Run full test suite: `pytest --cov=src --cov-fail-under=80`
2. Update API documentation if needed
3. Proceed to 005-progress-tracking (depends on quiz attempts)
