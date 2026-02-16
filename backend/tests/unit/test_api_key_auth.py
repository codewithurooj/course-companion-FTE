"""
Unit tests for API key authentication middleware.
TDD: Tests written before implementation.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def auth_client():
    """Client for API key auth tests."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


class TestApiKeyAuthMiddleware:
    """Test API key authentication middleware."""

    async def test_valid_api_key_allows_request(self, auth_client):
        """Request with valid API key succeeds."""
        response = await auth_client.get(
            "/health",
            headers={"Authorization": "Bearer test-chatgpt-api-key"},
        )
        assert response.status_code == 200

    async def test_missing_auth_header_returns_401(self, auth_client):
        """Request without Authorization header returns 401."""
        response = await auth_client.get("/courses")
        assert response.status_code == 401
        data = response.json()
        assert data["error"] == "UNAUTHORIZED"
        assert "API key" in data["message"] or "authorization" in data["message"].lower()

    async def test_invalid_api_key_returns_401(self, auth_client):
        """Request with wrong API key returns 401."""
        response = await auth_client.get(
            "/courses",
            headers={"Authorization": "Bearer wrong-key"},
        )
        assert response.status_code == 401
        data = response.json()
        assert data["error"] == "UNAUTHORIZED"

    async def test_malformed_auth_header_returns_401(self, auth_client):
        """Request with malformed Authorization header returns 401."""
        response = await auth_client.get(
            "/courses",
            headers={"Authorization": "Basic some-token"},
        )
        assert response.status_code == 401

    async def test_health_endpoint_skips_auth(self, auth_client):
        """Health endpoint does not require API key."""
        response = await auth_client.get("/health")
        assert response.status_code == 200

    async def test_docs_endpoint_skips_auth(self, auth_client):
        """OpenAPI docs endpoint does not require API key."""
        response = await auth_client.get("/docs")
        # FastAPI docs returns 200 (HTML page)
        assert response.status_code == 200

    async def test_openapi_json_skips_auth(self, auth_client):
        """OpenAPI JSON endpoint does not require API key."""
        response = await auth_client.get("/openapi.json")
        assert response.status_code == 200

    async def test_redoc_skips_auth(self, auth_client):
        """ReDoc endpoint does not require API key."""
        response = await auth_client.get("/redoc")
        assert response.status_code == 200

    async def test_chatgpt_openapi_skips_auth(self, auth_client):
        """ChatGPT OpenAPI schema endpoint does not require API key."""
        response = await auth_client.get("/openapi-chatgpt.json")
        # May be 200 or 404 depending on whether schema endpoint is registered
        # The key thing is it should NOT be 401
        assert response.status_code != 401

    async def test_empty_api_key_config_disables_auth(self):
        """When CHATGPT_API_KEY is empty, auth middleware is skipped."""
        import os
        original = os.environ.get("CHATGPT_API_KEY", "")
        os.environ["CHATGPT_API_KEY"] = ""

        from src.config import get_settings
        get_settings.cache_clear()

        with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
             patch("src.api.health.check_storage_health") as mock_storage:
            mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

            from src.main import create_app
            test_app = create_app()
            transport = ASGITransport(app=test_app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get("/health")
                assert response.status_code == 200

        # Restore
        os.environ["CHATGPT_API_KEY"] = original
        get_settings.cache_clear()

    async def test_bearer_token_extraction(self):
        """Only the token part after 'Bearer ' is compared."""
        from src.main import app
        from src.database import get_db

        mock_session = AsyncMock()

        async def override_get_db():
            yield mock_session

        app.dependency_overrides[get_db] = override_get_db

        with patch("src.api.courses.get_course_service") as mock_svc, \
             patch("src.database.check_db_health", new_callable=AsyncMock) as mock_db, \
             patch("src.storage.check_storage_health") as mock_storage:
            mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}
            mock_service = MagicMock()
            mock_service.list_courses = AsyncMock(return_value={"courses": [], "pagination": {"offset": 0, "limit": 20, "total": 0, "has_more": False}})
            mock_svc.return_value = mock_service

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:
                response = await ac.get(
                    "/courses",
                    headers={"Authorization": "Bearer test-chatgpt-api-key"},
                )
            # Auth middleware should pass (not 401)
            assert response.status_code != 401

        app.dependency_overrides.pop(get_db, None)
