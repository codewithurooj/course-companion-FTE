"""
Integration tests for explicit user initiation (US5).
Verifies no background processes or auto-triggers invoke adaptive path generation.
FR-004: System MUST require explicit user action to trigger path generation.
"""
import ast
import os

import pytest


class TestExplicitInitiation:
    """Verify that AdaptivePathService is ONLY called from the explicit POST endpoint."""

    def test_no_event_handlers_auto_trigger_llm(self):
        """Verify no event handlers or signals auto-trigger LLM calls on quiz completion."""
        # Scan all Phase 1 API files for references to adaptive_path_service
        api_dir = os.path.join("src", "api")
        forbidden_imports = []

        for root, dirs, files in os.walk(api_dir):
            # Skip the premium directory — that's where explicit calls live
            if "premium" in root:
                continue
            for f in files:
                if not f.endswith(".py"):
                    continue
                filepath = os.path.join(root, f)
                with open(filepath, "r") as fh:
                    content = fh.read()
                if "adaptive_path" in content or "generate_path" in content:
                    forbidden_imports.append(filepath)

        assert forbidden_imports == [], (
            f"Phase 1 files reference adaptive path service (FR-004 violation): {forbidden_imports}"
        )

    def test_no_background_tasks_invoke_adaptive_path(self):
        """Verify no background tasks or scheduled jobs invoke adaptive path."""
        services_dir = os.path.join("src", "services")
        violations = []

        for f in os.listdir(services_dir):
            if not f.endswith(".py"):
                continue
            # Skip the adaptive_path_service itself
            if f == "adaptive_path_service.py":
                continue
            filepath = os.path.join(services_dir, f)
            with open(filepath, "r") as fh:
                content = fh.read()
            if "adaptive_path" in content or "generate_path" in content:
                violations.append(filepath)

        assert violations == [], (
            f"Other services reference adaptive path (potential auto-trigger): {violations}"
        )

    def test_adaptive_path_only_via_post_endpoint(self):
        """Verify adaptive path endpoint requires explicit POST (not triggered by GET)."""
        from src.api.premium.adaptive_path import router

        routes = [r for r in router.routes if hasattr(r, "methods")]
        adaptive_routes = [r for r in routes if "/adaptive-path" in r.path]

        for route in adaptive_routes:
            # Only POST should be allowed
            assert "POST" in route.methods, (
                f"Adaptive path must be POST-only, found: {route.methods}"
            )
            assert "GET" not in route.methods, (
                "Adaptive path must NOT respond to GET requests"
            )
