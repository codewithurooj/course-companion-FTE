"""
Integration tests for ChatGPT domain CORS configuration.
Verifies that ChatGPT domains (chat.openai.com, chatgpt.com) get proper CORS headers.
"""
import pytest
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def cors_client():
    """Client for CORS tests."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


class TestChatGPTCorsConfiguration:
    """Test CORS configuration allows ChatGPT domains."""

    async def test_chat_openai_origin_allowed(self, cors_client):
        """Requests from https://chat.openai.com get CORS headers."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "https://chat.openai.com"},
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "https://chat.openai.com"

    async def test_chatgpt_com_origin_allowed(self, cors_client):
        """Requests from https://chatgpt.com get CORS headers."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "https://chatgpt.com"},
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "https://chatgpt.com"

    async def test_chatgpt_preflight_returns_allowed_methods(self, cors_client):
        """OPTIONS preflight from ChatGPT domain returns allowed methods."""
        response = await cors_client.options(
            "/health",
            headers={
                "Origin": "https://chatgpt.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert response.status_code == 200
        allow_methods = response.headers.get("access-control-allow-methods", "")
        assert "POST" in allow_methods

    async def test_chatgpt_preflight_allows_authorization_header(self, cors_client):
        """OPTIONS preflight from ChatGPT allows Authorization header."""
        response = await cors_client.options(
            "/health",
            headers={
                "Origin": "https://chatgpt.com",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Authorization",
            },
        )
        assert response.status_code == 200
        assert "access-control-allow-headers" in response.headers

    async def test_chatgpt_credentials_allowed(self, cors_client):
        """CORS allows credentials for ChatGPT domains."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "https://chatgpt.com"},
        )
        assert response.headers.get("access-control-allow-credentials") == "true"
