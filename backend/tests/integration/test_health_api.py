"""
Integration tests for the /health endpoint.
TDD: Write FIRST, verify FAIL before implementation.
"""
import pytest
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def healthy_client():
    """Client where all components are healthy."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 5.2}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 120.5}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


@pytest.fixture
async def degraded_client():
    """Client where storage is unhealthy (degraded overall)."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 5.2}
        mock_storage.return_value = {"status": "unhealthy", "message": "Connection timeout"}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


@pytest.fixture
async def unhealthy_client():
    """Client where all components are unhealthy."""
    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "unhealthy", "message": "DB unreachable"}
        mock_storage.return_value = {"status": "unhealthy", "message": "R2 unreachable"}

        from src.main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac


class TestHealthEndpointHappy:
    """Test healthy service responses."""

    async def test_health_returns_200(self, healthy_client):
        response = await healthy_client.get("/health")
        assert response.status_code == 200

    async def test_health_returns_status(self, healthy_client):
        response = await healthy_client.get("/health")
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"

    async def test_health_returns_timestamp(self, healthy_client):
        response = await healthy_client.get("/health")
        data = response.json()
        assert "timestamp" in data

    async def test_health_returns_version(self, healthy_client):
        response = await healthy_client.get("/health")
        data = response.json()
        assert "version" in data

    async def test_health_includes_database_component(self, healthy_client):
        response = await healthy_client.get("/health")
        data = response.json()
        assert "components" in data
        assert "database" in data["components"]
        assert data["components"]["database"]["status"] == "healthy"
        assert "latency_ms" in data["components"]["database"]

    async def test_health_includes_storage_component(self, healthy_client):
        response = await healthy_client.get("/health")
        data = response.json()
        assert "components" in data
        assert "storage" in data["components"]
        assert data["components"]["storage"]["status"] == "healthy"
        assert "latency_ms" in data["components"]["storage"]


class TestHealthEndpointDegraded:
    """Test degraded service responses."""

    async def test_degraded_returns_200(self, degraded_client):
        """Degraded status still returns 200 (not 503)."""
        response = await degraded_client.get("/health")
        assert response.status_code == 200

    async def test_degraded_status_when_one_component_fails(self, degraded_client):
        response = await degraded_client.get("/health")
        data = response.json()
        assert data["status"] == "degraded"

    async def test_degraded_shows_unhealthy_component_message(self, degraded_client):
        response = await degraded_client.get("/health")
        data = response.json()
        assert data["components"]["storage"]["status"] == "unhealthy"
        assert data["components"]["storage"]["message"] == "Connection timeout"


class TestHealthEndpointUnhealthy:
    """Test unhealthy service responses."""

    async def test_unhealthy_returns_503(self, unhealthy_client):
        response = await unhealthy_client.get("/health")
        assert response.status_code == 503

    async def test_unhealthy_status_when_all_components_fail(self, unhealthy_client):
        response = await unhealthy_client.get("/health")
        data = response.json()
        assert data["status"] == "unhealthy"
