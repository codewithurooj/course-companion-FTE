"""
Unit tests for ChatGPT OpenAPI schema endpoint.
"""
import pytest
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def schema_client():
    """Client for schema endpoint tests."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        # Reset cached schema before each test
        import src.api.chatgpt_schema as schema_module
        schema_module._cached_schema = None

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


class TestChatGPTSchemaEndpoint:
    """Test the /openapi-chatgpt.json endpoint."""

    async def test_schema_endpoint_returns_200(self, schema_client):
        """Schema endpoint returns 200 OK."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        assert response.status_code == 200

    async def test_schema_returns_json(self, schema_client):
        """Schema endpoint returns valid JSON."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        data = response.json()
        assert isinstance(data, dict)

    async def test_schema_has_openapi_version(self, schema_client):
        """Schema includes OpenAPI version."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        data = response.json()
        assert "openapi" in data
        assert data["openapi"] == "3.1.0"

    async def test_schema_has_info(self, schema_client):
        """Schema includes info section with title."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        data = response.json()
        assert "info" in data
        assert "title" in data["info"]
        assert "Course Companion" in data["info"]["title"]

    async def test_schema_has_all_eight_operations(self, schema_client):
        """Schema defines all 8 ChatGPT action operations."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        data = response.json()
        expected_operations = {
            "getChapterContent",
            "getNextChapter",
            "getChapterQuiz",
            "submitQuiz",
            "getUserProgress",
            "getUserStreak",
            "searchContent",
            "checkAccess",
        }
        actual_operations = set()
        for path_item in data.get("paths", {}).values():
            for method in path_item.values():
                if isinstance(method, dict) and "operationId" in method:
                    actual_operations.add(method["operationId"])

        assert expected_operations == actual_operations

    async def test_schema_has_security_scheme(self, schema_client):
        """Schema defines API key security scheme."""
        response = await schema_client.get(
            "/openapi-chatgpt.json",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        data = response.json()
        assert "components" in data
        assert "securitySchemes" in data["components"]
        assert "ApiKeyAuth" in data["components"]["securitySchemes"]

    async def test_schema_does_not_require_auth(self, schema_client):
        """Schema endpoint is accessible without API key (for GPT Builder import)."""
        response = await schema_client.get("/openapi-chatgpt.json")
        assert response.status_code == 200

    async def test_schema_is_cached(self, schema_client):
        """Schema is loaded once and cached in memory."""
        import src.api.chatgpt_schema as schema_module

        # First call loads the schema
        response1 = await schema_client.get("/openapi-chatgpt.json")
        assert response1.status_code == 200

        # Cache should be populated now
        assert schema_module._cached_schema is not None

        # Second call uses cache
        response2 = await schema_client.get("/openapi-chatgpt.json")
        assert response2.status_code == 200
        assert response1.json() == response2.json()
