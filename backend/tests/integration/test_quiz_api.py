"""
Integration tests for quiz API endpoints.
"""
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient


# ─── Sample quiz data ────────────────────────────────────────────────────────

SAMPLE_QUIZ_QUESTIONS = [
    {
        "id": "q1",
        "question_type": "multiple_choice",
        "prompt": "What keyword defines a function in Python?",
        "options": [
            {"id": "a", "text": "function"},
            {"id": "b", "text": "def"},
            {"id": "c", "text": "fn"},
        ],
        "correct_answer": "b",
        "explanation": "The 'def' keyword defines functions in Python.",
    },
    {
        "id": "q2",
        "question_type": "true_false",
        "prompt": "Python is a statically typed language.",
        "correct_answer": False,
        "explanation": "Python is dynamically typed.",
    },
    {
        "id": "q3",
        "question_type": "fill_in_blank",
        "prompt": "To print output you use the _____ function.",
        "correct_answer": "print",
        "explanation": "The print() function outputs text to the console.",
    },
]


def _make_quiz_model(quiz_id=None, chapter_id=None, questions=None):
    """Create a mock Quiz model object."""
    mock = MagicMock()
    mock.id = quiz_id or uuid4()
    mock.chapter_id = chapter_id or uuid4()
    mock.title = "Python Basics Quiz"
    mock.passing_score = 70
    mock.questions = questions or SAMPLE_QUIZ_QUESTIONS
    mock.quiz_type = "practice"
    return mock


def _make_chapter_model(chapter_id=None):
    """Create a mock Chapter model object."""
    mock = MagicMock()
    mock.id = chapter_id or uuid4()
    mock.title = "Introduction to Python"
    return mock


def _make_attempt_model(quiz_id, score=85, passed=True):
    """Create a mock QuizAttempt model object."""
    from datetime import datetime
    mock = MagicMock()
    mock.id = uuid4()
    mock.quiz_id = quiz_id
    mock.score = score
    mock.passed = passed
    mock.created_at = datetime.now()
    return mock


def _create_mock_db_session():
    """Create a mock AsyncSession that works with FastAPI dependency injection."""
    session = AsyncMock()
    session.add = MagicMock()
    session.commit = AsyncMock()
    session.refresh = AsyncMock()
    session.close = AsyncMock()
    return session


async def _quiz_client_with_mock_db(mock_session):
    """Create an AsyncClient with DB dependency overridden."""
    from src.main import app
    from src.database import get_db

    async def override_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test", headers={"Authorization": "Bearer test-chatgpt-api-key"}) as ac:
        yield ac

    app.dependency_overrides.pop(get_db, None)


# ─── T013: GET /chapters/{chapter_id}/quiz tests ────────────────────────────

class TestGetChapterQuiz:
    """Integration tests for GET /chapters/{chapter_id}/quiz."""

    @pytest.mark.asyncio
    async def test_returns_200_with_quiz_answers_hidden(self):
        chapter_id = uuid4()
        quiz = _make_quiz_model(chapter_id=chapter_id)
        chapter = _make_chapter_model(chapter_id)

        session = _create_mock_db_session()
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = chapter
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(side_effect=[chapter_result, quiz_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(f"/chapters/{chapter_id}/quiz")

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Python Basics Quiz"
        assert data["passing_score"] == 70
        assert data["question_count"] == 3
        for q in data["questions"]:
            assert "correct_answer" not in q
            assert "explanation" not in q

    @pytest.mark.asyncio
    async def test_questions_have_required_fields(self):
        chapter_id = uuid4()
        quiz = _make_quiz_model(chapter_id=chapter_id)
        chapter = _make_chapter_model(chapter_id)

        session = _create_mock_db_session()
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = chapter
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(side_effect=[chapter_result, quiz_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(f"/chapters/{chapter_id}/quiz")

        data = response.json()
        for q in data["questions"]:
            assert "id" in q
            assert "question_type" in q
            assert "prompt" in q

    @pytest.mark.asyncio
    async def test_returns_404_when_chapter_has_no_quiz(self):
        chapter_id = uuid4()
        chapter = _make_chapter_model(chapter_id)

        session = _create_mock_db_session()
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = chapter
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(side_effect=[chapter_result, quiz_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(f"/chapters/{chapter_id}/quiz")

        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "no_quiz_for_chapter"

    @pytest.mark.asyncio
    async def test_returns_404_when_chapter_not_found(self):
        chapter_id = uuid4()

        session = _create_mock_db_session()
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=chapter_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(f"/chapters/{chapter_id}/quiz")

        assert response.status_code == 404
        data = response.json()
        assert data["error"] == "chapter_not_found"


# ─── T014: POST /quizzes/{quiz_id}/submit tests ─────────────────────────────

class TestSubmitQuiz:
    """Integration tests for POST /quizzes/{quiz_id}/submit."""

    @pytest.mark.asyncio
    async def test_returns_200_with_graded_result(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b", "q2": False, "q3": "print"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["score"] == 100
        assert data["passed"] is True
        assert data["total_questions"] == 3
        assert data["correct_count"] == 3
        assert "attempt_id" in data
        assert len(data["per_question_feedback"]) == 3

    @pytest.mark.asyncio
    async def test_incorrect_answers_fail(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "a", "q2": True, "q3": "wrong"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["score"] == 0
        assert data["passed"] is False

    @pytest.mark.asyncio
    async def test_returns_404_when_quiz_not_found(self):
        quiz_id = uuid4()
        user_id = uuid4()

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_returns_400_for_invalid_question_ids(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b", "q99": "x"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 400
        data = response.json()
        assert data["error"] == "invalid_question_ids"
        assert "q99" in data["details"]["invalid_ids"]

    @pytest.mark.asyncio
    async def test_missing_answers_graded_as_incorrect(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["score"] == 33
        assert data["correct_count"] == 1

    @pytest.mark.asyncio
    async def test_empty_submission_returns_zero(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["score"] == 0


# ─── T021: GET /users/{user_id}/quizzes/{quiz_id}/attempts tests ────────────

class TestGetAttemptHistory:
    """Integration tests for GET /users/{user_id}/quizzes/{quiz_id}/attempts."""

    @pytest.mark.asyncio
    async def test_returns_200_empty_for_new_user(self):
        user_id = uuid4()
        quiz_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        attempts_result = MagicMock()
        attempts_result.scalars.return_value.all.return_value = []
        session.execute = AsyncMock(side_effect=[quiz_result, attempts_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(
                f"/users/{user_id}/quizzes/{quiz_id}/attempts"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["attempts"] == []
        assert data["attempt_count"] == 0
        assert data["best_score"] is None

    @pytest.mark.asyncio
    async def test_returns_attempts_with_best_score(self):
        user_id = uuid4()
        quiz_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        attempt1 = _make_attempt_model(quiz_id, score=67, passed=False)
        attempt2 = _make_attempt_model(quiz_id, score=100, passed=True)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        attempts_result = MagicMock()
        attempts_result.scalars.return_value.all.return_value = [attempt2, attempt1]
        session.execute = AsyncMock(side_effect=[quiz_result, attempts_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(
                f"/users/{user_id}/quizzes/{quiz_id}/attempts"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["attempt_count"] == 2
        assert data["best_score"] == 100

    @pytest.mark.asyncio
    async def test_returns_404_when_quiz_not_found(self):
        user_id = uuid4()
        quiz_id = uuid4()

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = None
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(
                f"/users/{user_id}/quizzes/{quiz_id}/attempts"
            )

        assert response.status_code == 404


# ─── T023: Mixed question type grading tests ────────────────────────────────

class TestMixedQuestionTypeGrading:
    """Integration tests for US3 — mixed question type quizzes."""

    @pytest.mark.asyncio
    async def test_all_three_question_types_graded_correctly(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b", "q2": False, "q3": "print"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert response.status_code == 200
        data = response.json()
        feedback = {fb["question_id"]: fb for fb in data["per_question_feedback"]}
        # multiple_choice correct
        assert feedback["q1"]["is_correct"] is True
        # true_false correct
        assert feedback["q2"]["is_correct"] is True
        # fill_in_blank correct
        assert feedback["q3"]["is_correct"] is True

    @pytest.mark.asyncio
    async def test_multiple_choice_case_insensitive(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "B", "q2": False, "q3": "print"}},
                headers={"X-User-ID": str(user_id)},
            )

        data = response.json()
        feedback = {fb["question_id"]: fb for fb in data["per_question_feedback"]}
        assert feedback["q1"]["is_correct"] is True

    @pytest.mark.asyncio
    async def test_true_false_handles_string_input(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b", "q2": "false", "q3": "print"}},
                headers={"X-User-ID": str(user_id)},
            )

        data = response.json()
        feedback = {fb["question_id"]: fb for fb in data["per_question_feedback"]}
        assert feedback["q2"]["is_correct"] is True

    @pytest.mark.asyncio
    async def test_fill_in_blank_whitespace_case_insensitive(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b", "q2": False, "q3": "  PRINT  "}},
                headers={"X-User-ID": str(user_id)},
            )

        data = response.json()
        feedback = {fb["question_id"]: fb for fb in data["per_question_feedback"]}
        assert feedback["q3"]["is_correct"] is True

    @pytest.mark.asyncio
    async def test_feedback_includes_correct_answer_and_explanation(self):
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            response = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "a", "q2": True, "q3": "wrong"}},
                headers={"X-User-ID": str(user_id)},
            )

        data = response.json()
        for fb in data["per_question_feedback"]:
            assert "correct_answer" in fb
            assert "explanation" in fb
            assert fb["explanation"] != ""


# ─── T027: Edge case integration tests ──────────────────────────────────────

class TestQuizEdgeCases:
    """Integration tests for quiz edge cases."""

    @pytest.mark.asyncio
    async def test_resubmission_creates_new_attempt(self):
        """Unlimited retakes — each submission creates new attempt."""
        quiz_id = uuid4()
        user_id = uuid4()
        quiz = _make_quiz_model(quiz_id=quiz_id)

        session = _create_mock_db_session()
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(return_value=quiz_result)

        async for client in _quiz_client_with_mock_db(session):
            # First submission
            r1 = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "a"}},
                headers={"X-User-ID": str(user_id)},
            )
            # Second submission
            r2 = await client.post(
                f"/quizzes/{quiz_id}/submit",
                json={"answers": {"q1": "b"}},
                headers={"X-User-ID": str(user_id)},
            )

        assert r1.status_code == 200
        assert r2.status_code == 200
        # Different attempt IDs
        assert r1.json()["attempt_id"] != r2.json()["attempt_id"]
        # db.add called twice
        assert session.add.call_count == 2

    @pytest.mark.asyncio
    async def test_quiz_response_hides_true_false_options(self):
        """True/false questions should not have options in response."""
        chapter_id = uuid4()
        quiz = _make_quiz_model(chapter_id=chapter_id)
        chapter = _make_chapter_model(chapter_id)

        session = _create_mock_db_session()
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = chapter
        quiz_result = MagicMock()
        quiz_result.scalar_one_or_none.return_value = quiz
        session.execute = AsyncMock(side_effect=[chapter_result, quiz_result])

        async for client in _quiz_client_with_mock_db(session):
            response = await client.get(f"/chapters/{chapter_id}/quiz")

        data = response.json()
        q_map = {q["id"]: q for q in data["questions"]}
        # MC should have options
        assert q_map["q1"]["options"] is not None
        # TF should not
        assert q_map["q2"]["options"] is None
        # Fill-in should not
        assert q_map["q3"]["options"] is None
