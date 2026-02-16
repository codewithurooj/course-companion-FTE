"""
Unit tests for database health check.
TDD: Write FIRST, verify FAIL before implementation.
"""
import pytest
from unittest.mock import AsyncMock, patch


class TestCheckDbHealth:
    """Test check_db_health function."""

    async def test_returns_healthy_when_db_reachable(self):
        """Healthy DB returns status=healthy with latency_ms."""
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock()
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        mock_factory = lambda: mock_session

        with patch("src.database._get_session_factory", return_value=mock_factory):
            from src.database import check_db_health
            result = await check_db_health()

        assert result["status"] == "healthy"
        assert "latency_ms" in result
        assert isinstance(result["latency_ms"], float)

    async def test_returns_unhealthy_when_db_unreachable(self):
        """Unreachable DB returns status=unhealthy with message."""
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=ConnectionError("DB unreachable"))
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        mock_factory = lambda: mock_session

        with patch("src.database._get_session_factory", return_value=mock_factory):
            from src.database import check_db_health
            result = await check_db_health()

        assert result["status"] == "unhealthy"
        assert "message" in result

    async def test_handles_timeout_gracefully(self):
        """Timeout returns unhealthy without crashing."""
        mock_session = AsyncMock()
        mock_session.execute = AsyncMock(side_effect=TimeoutError("Connection timed out"))
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=False)

        mock_factory = lambda: mock_session

        with patch("src.database._get_session_factory", return_value=mock_factory):
            from src.database import check_db_health
            result = await check_db_health()

        assert result["status"] == "unhealthy"
        assert "message" in result
