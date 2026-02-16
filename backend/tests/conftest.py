"""
Shared test fixtures for backend tests.
"""
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

# Set test environment variables BEFORE importing app modules
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DEBUG", "false")
os.environ.setdefault("APP_VERSION", "0.1.0-test")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/testdb")
os.environ.setdefault("R2_ACCOUNT_ID", "test-account-id")
os.environ.setdefault("R2_ACCESS_KEY_ID", "test-access-key")
os.environ.setdefault("R2_SECRET_ACCESS_KEY", "test-secret-key")
os.environ.setdefault("R2_BUCKET_NAME", "test-bucket")
os.environ.setdefault("CHATGPT_API_KEY", "test-chatgpt-api-key")
os.environ.setdefault("CORS_ORIGINS_STR", "http://localhost:3000,https://chat.openai.com,https://chatgpt.com")
os.environ.setdefault("ANTHROPIC_API_KEY", "test-anthropic-api-key")
os.environ.setdefault("ANTHROPIC_MODEL", "claude-sonnet-4-5-20250929")
os.environ.setdefault("LLM_INPUT_TOKEN_COST", "0.000003")
os.environ.setdefault("LLM_OUTPUT_TOKEN_COST", "0.000015")
os.environ.setdefault("DEFAULT_PRO_MONTHLY_LIMIT", "5.00")
os.environ.setdefault("DEFAULT_TEAM_MONTHLY_LIMIT", "20.00")

# Clear cached settings so test env vars are picked up
from src.config import get_settings, Settings

get_settings.cache_clear()


@pytest.fixture
def test_settings() -> Settings:
    """Provide test settings with overridden values."""
    get_settings.cache_clear()
    settings = get_settings()
    yield settings
    get_settings.cache_clear()


@pytest.fixture
def mock_db_session():
    """Provide a mocked AsyncSession."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.close = AsyncMock()
    return session


@pytest.fixture
def mock_storage_client():
    """Provide a mocked boto3 S3 client."""
    client = MagicMock()
    client.head_bucket = MagicMock(return_value={})
    client.list_objects_v2 = MagicMock(return_value={"Contents": []})
    client.get_object = MagicMock()
    return client


@pytest.fixture
async def client():
    """Async HTTP client for integration tests.

    Includes the API key header so requests pass the ApiKeyAuthMiddleware.
    """
    # Patch health check dependencies to avoid real DB/R2 connections
    with patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.storage.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 50.0}

        from src.main import app
        transport = ASGITransport(app=app)
        headers = {"Authorization": "Bearer test-chatgpt-api-key"}
        async with AsyncClient(transport=transport, base_url="http://test", headers=headers) as ac:
            yield ac


# ─── Progress Tracking Fixtures ────────────────────────────────────────────


from uuid import uuid4, UUID
from datetime import datetime, date, timezone


FIXTURE_USER_ID = UUID("880e8400-e29b-41d4-a716-446655440003")
FIXTURE_USER_ID_2 = UUID("880e8400-e29b-41d4-a716-446655440099")
FIXTURE_COURSE_ID = UUID("110e8400-e29b-41d4-a716-446655440001")
FIXTURE_COURSE_ID_2 = UUID("110e8400-e29b-41d4-a716-446655440002")
FIXTURE_CHAPTER_IDS = [
    UUID("660e8400-e29b-41d4-a716-446655440001"),
    UUID("660e8400-e29b-41d4-a716-446655440002"),
    UUID("660e8400-e29b-41d4-a716-446655440003"),
    UUID("660e8400-e29b-41d4-a716-446655440004"),
    UUID("660e8400-e29b-41d4-a716-446655440005"),
]
FIXTURE_QUIZ_ID = UUID("550e8400-e29b-41d4-a716-446655440000")
NONEXISTENT_UUID = UUID("00000000-0000-0000-0000-000000000000")


@pytest.fixture
def user_id():
    """Fixed user UUID for progress tests."""
    return FIXTURE_USER_ID


@pytest.fixture
def user_id_2():
    """Second user UUID for multi-user tests."""
    return FIXTURE_USER_ID_2


@pytest.fixture
def course_id():
    """Fixed course UUID for progress tests."""
    return FIXTURE_COURSE_ID


@pytest.fixture
def chapter_ids():
    """List of chapter UUIDs for progress tests."""
    return FIXTURE_CHAPTER_IDS


@pytest.fixture
def nonexistent_id():
    """UUID that does not exist in the database."""
    return NONEXISTENT_UUID


@pytest.fixture
def sample_streak_data():
    """Factory for creating streak test data."""
    def _make(current=0, longest=0, last_date=None):
        return {
            "current_streak": current,
            "longest_streak": longest,
            "last_activity_date": last_date,
        }
    return _make


@pytest.fixture
def utc_today():
    """Today's date in UTC."""
    return datetime.now(timezone.utc).date()


# ─── Premium Feature Fixtures ─────────────────────────────────────────────

from datetime import timedelta
from decimal import Decimal

from src.models.user import SubscriptionTier
from src.services.llm_service import LLMResponse


FIXTURE_PRO_USER_ID = UUID("990e8400-e29b-41d4-a716-446655440001")


@pytest.fixture
def pro_user_id():
    """Fixed Pro-tier user UUID for premium tests."""
    return FIXTURE_PRO_USER_ID


@pytest.fixture
def mock_pro_user():
    """Pro-tier user mock with active subscription."""
    user = MagicMock()
    user.id = FIXTURE_PRO_USER_ID
    user.email = "pro@example.com"
    user.display_name = "Pro User"
    user.subscription_tier = SubscriptionTier.PRO
    user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return user


@pytest.fixture
def mock_llm_response():
    """Mock LLM response with valid adaptive path JSON."""
    import json
    return LLMResponse(
        text=json.dumps({
            "recommended_chapters": [
                {
                    "chapter_id": str(FIXTURE_CHAPTER_IDS[0]),
                    "chapter_title": "Python Basics",
                    "priority": 1,
                    "reason": "Low quiz score indicates knowledge gaps",
                },
                {
                    "chapter_id": str(FIXTURE_CHAPTER_IDS[1]),
                    "chapter_title": "Data Types",
                    "priority": 2,
                    "reason": "Foundation needed for later chapters",
                },
            ],
            "focus_areas": ["variable types", "control flow", "functions"],
            "estimated_study_time_minutes": 60,
            "reasoning": "Based on your quiz performance, focusing on basics will build a strong foundation.",
        }),
        input_tokens=800,
        output_tokens=400,
    )


@pytest.fixture
def mock_llm_service(mock_llm_response):
    """Mocked LLM service that returns a valid adaptive path response."""
    service = AsyncMock()
    service.generate = AsyncMock(return_value=mock_llm_response)
    return service


@pytest.fixture
def sample_usage_records():
    """Factory for creating sample UsageRecord data."""
    def _make(count=3, cost_each=Decimal("0.009")):
        records = []
        for i in range(count):
            records.append({
                "id": uuid4(),
                "user_id": FIXTURE_PRO_USER_ID,
                "feature": "adaptive_path",
                "input_tokens": 800,
                "output_tokens": 400,
                "cost_usd": cost_each,
                "model_id": "claude-sonnet",
                "created_at": datetime.now(timezone.utc) - timedelta(hours=i),
            })
        return records
    return _make


@pytest.fixture
def sample_cost_ceiling():
    """Default cost ceiling for Pro tier."""
    return {
        "tier": SubscriptionTier.PRO,
        "monthly_limit_usd": Decimal("5.00"),
        "warning_threshold_pct": 80,
    }


# ─── Assessment (009) Fixtures ───────────────────────────────────────────────

FIXTURE_TEAM_USER_ID = UUID("990e8400-e29b-41d4-a716-446655440002")
FIXTURE_FREE_USER_ID = UUID("990e8400-e29b-41d4-a716-446655440003")
FIXTURE_PREMIUM_USER_ID = UUID("990e8400-e29b-41d4-a716-446655440004")


@pytest.fixture
def sample_assessment_request():
    """Valid AssessmentRequest dict."""
    return {
        "question": "Explain how recursion works with an example.",
        "student_answer": (
            "Recursion is when a function calls itself. "
            "For example, factorial(n) = n * factorial(n-1) with base case factorial(1) = 1."
        ),
        "rubric": (
            "Must explain self-referential function calls (2pts), "
            "base case (2pts), provide working example (3pts), "
            "explain call stack (3pts)"
        ),
        "max_points": 10,
    }


@pytest.fixture
def mock_assessment_llm_response():
    """Valid LLM JSON response for assessment grading."""
    import json
    return LLMResponse(
        text=json.dumps({
            "score": 7,
            "feedback": "Good understanding of recursion fundamentals.",
            "strengths": [
                "Correctly defined recursion as self-referential function calls",
                "Provided a valid factorial example",
                "Identified the base case correctly",
            ],
            "areas_to_improve": [
                "Explain the call stack mechanism",
                "Show how recursive calls build up before resolving",
            ],
            "model_answer": (
                "Recursion is a programming technique where a function calls itself "
                "to solve a problem by breaking it into smaller subproblems."
            ),
        }),
        input_tokens=800,
        output_tokens=700,
    )


@pytest.fixture
def mock_team_user():
    """Team-tier user mock with active subscription."""
    user = MagicMock()
    user.id = FIXTURE_TEAM_USER_ID
    user.email = "team@example.com"
    user.display_name = "Team User"
    user.subscription_tier = SubscriptionTier.TEAM
    user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return user


@pytest.fixture
def mock_free_user():
    """Free-tier user mock."""
    user = MagicMock()
    user.id = FIXTURE_FREE_USER_ID
    user.email = "free@example.com"
    user.display_name = "Free User"
    user.subscription_tier = SubscriptionTier.FREE
    user.subscription_expires_at = None
    return user


@pytest.fixture
def mock_premium_user():
    """Premium-tier user mock with active subscription."""
    user = MagicMock()
    user.id = FIXTURE_PREMIUM_USER_ID
    user.email = "premium@example.com"
    user.display_name = "Premium User"
    user.subscription_tier = SubscriptionTier.PREMIUM
    user.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=30)
    return user


@pytest.fixture
def mock_assessment_llm_service(mock_assessment_llm_response):
    """Mocked LLM service that returns a valid assessment grading response."""
    service = AsyncMock()
    service.generate = AsyncMock(return_value=mock_assessment_llm_response)
    return service
