"""
Phase 1 API isolation test — verifies existing deterministic APIs
are unaffected by premium feature addition (FR-015, FR-016, FR-017).
"""
import pytest


class TestPhase1Isolation:
    """Verify Phase 1 APIs still work correctly after premium feature addition."""

    @pytest.mark.asyncio
    async def test_health_endpoint_unaffected(self, client):
        """Health endpoint still responds (may be degraded without real DB)."""
        response = await client.get("/health")
        # Health endpoint should respond, even if dependencies are unhealthy
        assert response.status_code in (200, 503)

    @pytest.mark.asyncio
    async def test_premium_routes_exist_under_premium_prefix(self, client):
        """Premium routes are under /premium/* prefix, not mixed with Phase 1."""
        # Without auth should get 401, but the route exists
        response = await client.post("/premium/adaptive-path", json={})
        assert response.status_code == 401  # Auth required, but route exists

    @pytest.mark.asyncio
    async def test_phase1_router_does_not_import_premium_services(self):
        """Phase 1 router file does not import premium service code."""
        import inspect
        from src.api import router as router_module
        source = inspect.getsource(router_module)
        # Should include premium router, but NOT premium services
        assert "adaptive_path_service" not in source
        assert "llm_service" not in source
        assert "usage_service" not in source

    def test_phase1_api_modules_have_no_premium_dependencies(self):
        """Phase 1 API modules do not import from premium or LLM services."""
        import os

        api_dir = os.path.join("src", "api")
        violations = []

        for f in os.listdir(api_dir):
            if not f.endswith(".py") or f == "__init__.py":
                continue
            filepath = os.path.join(api_dir, f)
            with open(filepath, "r") as fh:
                content = fh.read()
            for forbidden in ["llm_service", "adaptive_path_service", "usage_service"]:
                if forbidden in content:
                    violations.append(f"{filepath} imports {forbidden}")

        assert violations == [], (
            f"Phase 1 API files have premium dependencies (FR-017 violation): {violations}"
        )

    def test_premium_package_is_separate(self):
        """Premium package exists as a separate sub-package."""
        import os
        premium_dir = os.path.join("src", "api", "premium")
        assert os.path.isdir(premium_dir), "Premium package directory must exist"
        assert os.path.isfile(os.path.join(premium_dir, "__init__.py"))
        assert os.path.isfile(os.path.join(premium_dir, "router.py"))
        assert os.path.isfile(os.path.join(premium_dir, "adaptive_path.py"))
        assert os.path.isfile(os.path.join(premium_dir, "usage.py"))

    def test_phase1_openapi_routes_exist(self, client):
        """Phase 1 routes are still registered in the app."""
        from src.main import app
        route_paths = [r.path for r in app.routes if hasattr(r, "path")]
        # Verify Phase 1 routes are present
        assert "/health" in route_paths
        # Verify premium routes are also present but separate
        premium_paths = [p for p in route_paths if "/premium" in p]
        assert len(premium_paths) > 0, "Premium routes should be registered"
