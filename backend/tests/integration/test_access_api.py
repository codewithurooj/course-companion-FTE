"""
Integration tests for GET /access/check endpoint.
TDD RED PHASE: These tests verify the access control API end-to-end.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from src.models.user import SubscriptionTier


FREE_USER_ID = uuid4()
PREMIUM_USER_ID = uuid4()
FREE_CHAPTER_ID = uuid4()  # Chapter 1 (free)
PREMIUM_CHAPTER_ID = uuid4()  # Chapter 4 (premium)
NONEXISTENT_ID = uuid4()


def _mock_user(user_id, tier=SubscriptionTier.FREE):
    """Create a mock User object."""
    user = MagicMock()
    user.id = user_id
    user.subscription_tier = tier
    return user


def _mock_chapter(chapter_id, order=1, is_premium=False, title="Test Chapter"):
    """Create a mock Chapter object."""
    ch = MagicMock()
    ch.id = chapter_id
    ch.order = order
    ch.is_premium = is_premium
    ch.title = title
    return ch


@pytest.mark.asyncio
async def test_access_granted_free_user_free_chapter(client):
    """GET /access/check returns allowed=true for free user on chapter 1-3."""
    with patch("src.api.access.get_db") as mock_get_db:
        session = AsyncMock()

        # Mock user lookup
        user_result = MagicMock()
        user_result.scalar_one_or_none.return_value = _mock_user(
            FREE_USER_ID, SubscriptionTier.FREE
        )

        # Mock chapter lookup
        chapter_result = MagicMock()
        chapter_result.scalar_one_or_none.return_value = _mock_chapter(
            FREE_CHAPTER_ID, order=1, is_premium=False, title="Getting Started"
        )

        session.execute = AsyncMock(side_effect=[user_result, chapter_result])

        async def override_db():
            yield session

        mock_get_db.return_value = override_db()

        with patch("src.api.access.get_db", return_value=session):
            # Use direct service patching approach
            with patch("src.api.access._lookup_user_and_chapter") as mock_lookup:
                mock_lookup.return_value = (
                    _mock_user(FREE_USER_ID, SubscriptionTier.FREE),
                    _mock_chapter(FREE_CHAPTER_ID, order=1, is_premium=False, title="Getting Started"),
                )

                response = await client.get(
                    "/access/check",
                    params={
                        "user_id": str(FREE_USER_ID),
                        "chapter_id": str(FREE_CHAPTER_ID),
                    },
                )

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is True
    assert data["user_tier"] == "free"


@pytest.mark.asyncio
async def test_access_denied_free_user_premium_chapter(client):
    """GET /access/check returns allowed=false for free user on chapter 4+."""
    with patch("src.api.access._lookup_user_and_chapter") as mock_lookup:
        mock_lookup.return_value = (
            _mock_user(FREE_USER_ID, SubscriptionTier.FREE),
            _mock_chapter(PREMIUM_CHAPTER_ID, order=4, is_premium=True, title="Advanced"),
        )

        response = await client.get(
            "/access/check",
            params={
                "user_id": str(FREE_USER_ID),
                "chapter_id": str(PREMIUM_CHAPTER_ID),
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is False
    assert data["user_tier"] == "free"
    assert data["required_tier"] == "premium"
    assert data["upgrade_prompt"] is not None
    assert data["upgrade_prompt"]["price"] == "$9.99/mo"


@pytest.mark.asyncio
async def test_access_granted_premium_user_premium_chapter(client):
    """GET /access/check returns allowed=true for premium user on any chapter."""
    with patch("src.api.access._lookup_user_and_chapter") as mock_lookup:
        mock_lookup.return_value = (
            _mock_user(PREMIUM_USER_ID, SubscriptionTier.PREMIUM),
            _mock_chapter(PREMIUM_CHAPTER_ID, order=4, is_premium=True, title="Advanced"),
        )

        response = await client.get(
            "/access/check",
            params={
                "user_id": str(PREMIUM_USER_ID),
                "chapter_id": str(PREMIUM_CHAPTER_ID),
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["allowed"] is True
    assert data["user_tier"] == "premium"


@pytest.mark.asyncio
async def test_access_check_user_not_found(client):
    """GET /access/check returns 404 when user not found."""
    with patch("src.api.access._lookup_user_and_chapter") as mock_lookup:
        mock_lookup.return_value = (None, None)

        response = await client.get(
            "/access/check",
            params={
                "user_id": str(NONEXISTENT_ID),
                "chapter_id": str(FREE_CHAPTER_ID),
            },
        )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_access_check_chapter_not_found(client):
    """GET /access/check returns 404 when chapter not found."""
    with patch("src.api.access._lookup_user_and_chapter") as mock_lookup:
        mock_lookup.return_value = (
            _mock_user(FREE_USER_ID, SubscriptionTier.FREE),
            None,
        )

        response = await client.get(
            "/access/check",
            params={
                "user_id": str(FREE_USER_ID),
                "chapter_id": str(NONEXISTENT_ID),
            },
        )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_access_check_missing_params(client):
    """GET /access/check without required params returns 422."""
    response = await client.get("/access/check")
    assert response.status_code == 422
