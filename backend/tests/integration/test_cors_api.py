"""
Integration tests for CORS configuration.
TDD: Tests for cross-origin request handling.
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


class TestCorsConfiguration:
    """Test CORS middleware configuration."""

    async def test_allowed_origin_gets_cors_header(self, cors_client):
        """Request from allowed origin includes Access-Control-Allow-Origin."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"},
        )
        assert response.status_code == 200
        assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"

    async def test_preflight_returns_allowed_methods(self, cors_client):
        """OPTIONS preflight returns allowed methods."""
        response = await cors_client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 200
        allow_methods = response.headers.get("access-control-allow-methods", "")
        assert "GET" in allow_methods

    async def test_preflight_returns_allowed_headers(self, cors_client):
        """OPTIONS preflight returns allowed headers."""
        response = await cors_client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert response.status_code == 200
        assert "access-control-allow-headers" in response.headers

    async def test_unauthorized_origin_no_cors_header(self, cors_client):
        """Request from unauthorized origin does NOT include permissive CORS header."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "http://evil.example.com"},
        )
        cors_header = response.headers.get("access-control-allow-origin", "")
        assert cors_header != "http://evil.example.com"
        assert cors_header != "*"

    async def test_credentials_allowed(self, cors_client):
        """CORS allows credentials."""
        response = await cors_client.get(
            "/health",
            headers={"Origin": "http://localhost:3000"},
        )
        assert response.headers.get("access-control-allow-credentials") == "true"
