"""
Contract tests for health endpoint response schema.
Validates HealthResponse matches openapi.yaml contract.
TDD: Write FIRST, verify FAIL before implementation.
"""
import pytest
from pydantic import ValidationError

from src.schemas.health import ComponentHealth, HealthResponse, HealthStatus


class TestHealthStatusEnum:
    """Verify HealthStatus enum matches openapi.yaml contract."""

    def test_healthy_value(self):
        assert HealthStatus.HEALTHY == "healthy"

    def test_degraded_value(self):
        assert HealthStatus.DEGRADED == "degraded"

    def test_unhealthy_value(self):
        assert HealthStatus.UNHEALTHY == "unhealthy"

    def test_enum_has_exactly_three_values(self):
        assert len(HealthStatus) == 3


class TestComponentHealthSchema:
    """Verify ComponentHealth schema matches openapi.yaml."""

    def test_healthy_component_with_latency(self):
        component = ComponentHealth(
            status=HealthStatus.HEALTHY,
            latency_ms=5.2,
        )
        assert component.status == HealthStatus.HEALTHY
        assert component.latency_ms == 5.2
        assert component.message is None

    def test_unhealthy_component_with_message(self):
        component = ComponentHealth(
            status=HealthStatus.UNHEALTHY,
            message="Connection timeout",
        )
        assert component.status == HealthStatus.UNHEALTHY
        assert component.latency_ms is None
        assert component.message == "Connection timeout"

    def test_status_is_required(self):
        with pytest.raises(ValidationError):
            ComponentHealth()

    def test_latency_ms_is_optional(self):
        component = ComponentHealth(status=HealthStatus.HEALTHY)
        assert component.latency_ms is None

    def test_message_is_optional(self):
        component = ComponentHealth(status=HealthStatus.HEALTHY)
        assert component.message is None


class TestHealthResponseSchema:
    """Verify HealthResponse schema matches openapi.yaml contract."""

    def test_valid_healthy_response(self):
        response = HealthResponse(
            status=HealthStatus.HEALTHY,
            timestamp="2026-02-05T10:00:00Z",
            version="0.1.0",
            components={
                "database": ComponentHealth(
                    status=HealthStatus.HEALTHY,
                    latency_ms=5.2,
                ),
                "storage": ComponentHealth(
                    status=HealthStatus.HEALTHY,
                    latency_ms=120.5,
                ),
            },
        )
        assert response.status == HealthStatus.HEALTHY
        assert response.version == "0.1.0"
        assert "database" in response.components
        assert "storage" in response.components

    def test_valid_degraded_response(self):
        response = HealthResponse(
            status=HealthStatus.DEGRADED,
            timestamp="2026-02-05T10:00:00Z",
            version="0.1.0",
            components={
                "database": ComponentHealth(status=HealthStatus.HEALTHY, latency_ms=5.2),
                "storage": ComponentHealth(
                    status=HealthStatus.UNHEALTHY, message="Connection timeout"
                ),
            },
        )
        assert response.status == HealthStatus.DEGRADED

    def test_status_is_required(self):
        with pytest.raises(ValidationError):
            HealthResponse(
                timestamp="2026-02-05T10:00:00Z",
                version="0.1.0",
                components={},
            )

    def test_timestamp_is_required(self):
        with pytest.raises(ValidationError):
            HealthResponse(
                status=HealthStatus.HEALTHY,
                version="0.1.0",
                components={},
            )

    def test_version_is_required(self):
        with pytest.raises(ValidationError):
            HealthResponse(
                status=HealthStatus.HEALTHY,
                timestamp="2026-02-05T10:00:00Z",
                components={},
            )

    def test_components_is_required(self):
        with pytest.raises(ValidationError):
            HealthResponse(
                status=HealthStatus.HEALTHY,
                timestamp="2026-02-05T10:00:00Z",
                version="0.1.0",
            )

    def test_response_serializes_to_json(self):
        response = HealthResponse(
            status=HealthStatus.HEALTHY,
            timestamp="2026-02-05T10:00:00Z",
            version="0.1.0",
            components={
                "database": ComponentHealth(status=HealthStatus.HEALTHY, latency_ms=5.2),
            },
        )
        data = response.model_dump(mode="json")
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert data["version"] == "0.1.0"
        assert "database" in data["components"]

    def test_503_response_schema_matches(self):
        """503 response uses same schema as 200 per openapi.yaml."""
        response = HealthResponse(
            status=HealthStatus.UNHEALTHY,
            timestamp="2026-02-05T10:00:00Z",
            version="0.1.0",
            components={
                "database": ComponentHealth(
                    status=HealthStatus.UNHEALTHY, message="DB down"
                ),
                "storage": ComponentHealth(
                    status=HealthStatus.UNHEALTHY, message="R2 down"
                ),
            },
        )
        assert response.status == HealthStatus.UNHEALTHY
