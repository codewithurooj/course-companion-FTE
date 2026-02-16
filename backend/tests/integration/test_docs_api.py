"""
Integration tests for API documentation endpoints.
TDD: Tests for /docs, /redoc, /openapi.json.
"""
import pytest
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def docs_client():
    """Client for documentation endpoint tests."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


class TestApiDocumentation:
    """Test API documentation endpoints."""

    async def test_swagger_docs_returns_200(self, docs_client):
        response = await docs_client.get("/docs")
        assert response.status_code == 200

    async def test_swagger_docs_returns_html(self, docs_client):
        response = await docs_client.get("/docs")
        assert "text/html" in response.headers.get("content-type", "")

    async def test_redoc_returns_200(self, docs_client):
        response = await docs_client.get("/redoc")
        assert response.status_code == 200

    async def test_redoc_returns_html(self, docs_client):
        response = await docs_client.get("/redoc")
        assert "text/html" in response.headers.get("content-type", "")

    async def test_openapi_json_returns_valid_schema(self, docs_client):
        response = await docs_client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "info" in data
        assert "paths" in data

    async def test_openapi_contains_health_endpoint(self, docs_client):
        response = await docs_client.get("/openapi.json")
        data = response.json()
        assert "/health" in data["paths"]

    async def test_openapi_has_correct_title(self, docs_client):
        response = await docs_client.get("/openapi.json")
        data = response.json()
        assert data["info"]["title"] == "Course Companion FTE API"

    async def test_openapi_has_correct_version(self, docs_client):
        response = await docs_client.get("/openapi.json")
        data = response.json()
        assert data["info"]["version"] == "0.1.0-test"
