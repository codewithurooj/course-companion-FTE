"""
Contract tests validating the ChatGPT OpenAPI schema against actual backend endpoints.
Ensures the hand-crafted chatgpt-app/openapi-chatgpt.yaml stays in sync with the
FastAPI routes. Covers all 8 ChatGPT Action operations across US1-US5.

TDD: Written BEFORE any schema changes — validates schema-API contract integrity.
"""
import pytest
from pathlib import Path

import yaml


# Load the ChatGPT OpenAPI schema once for all tests
SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent.parent / "chatgpt-app" / "openapi-chatgpt.yaml"


@pytest.fixture(scope="module")
def openapi_schema() -> dict:
    """Load the ChatGPT OpenAPI schema from YAML."""
    assert SCHEMA_PATH.exists(), f"ChatGPT OpenAPI schema not found at {SCHEMA_PATH}"
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="module")
def fastapi_routes() -> dict:
    """Extract all routes from the FastAPI app."""
    import os
    from unittest.mock import AsyncMock, patch

    with patch("src.api.health.check_db_health", new_callable=AsyncMock) as mock_db, \
         patch("src.api.health.check_storage_health") as mock_storage:
        mock_db.return_value = {"status": "healthy", "latency_ms": 1.0}
        mock_storage.return_value = {"status": "healthy", "latency_ms": 1.0}

        from src.main import app
        routes = {}
        for route in app.routes:
            if hasattr(route, "path") and hasattr(route, "methods"):
                for method in route.methods:
                    routes[(route.path, method.upper())] = route
        return routes


# ──────────────────────────────────────────────────────────────────────────────
# Schema Structure Validation
# ──────────────────────────────────────────────────────────────────────────────


class TestSchemaStructure:
    """Validate overall schema structure and metadata."""

    def test_schema_is_openapi_3_1(self, openapi_schema):
        """Schema uses OpenAPI 3.1.0."""
        assert openapi_schema["openapi"] == "3.1.0"

    def test_schema_has_info_section(self, openapi_schema):
        """Schema has an info section with title and version."""
        assert "info" in openapi_schema
        assert "title" in openapi_schema["info"]
        assert "version" in openapi_schema["info"]

    def test_schema_has_server_definition(self, openapi_schema):
        """Schema defines at least one server."""
        assert "servers" in openapi_schema
        assert len(openapi_schema["servers"]) >= 1

    def test_schema_has_security_scheme(self, openapi_schema):
        """Schema defines ApiKeyAuth security scheme."""
        schemes = openapi_schema.get("components", {}).get("securitySchemes", {})
        assert "ApiKeyAuth" in schemes
        assert schemes["ApiKeyAuth"]["type"] == "http"
        assert schemes["ApiKeyAuth"]["scheme"] == "bearer"

    def test_schema_has_global_security(self, openapi_schema):
        """Schema applies security globally."""
        assert "security" in openapi_schema
        security = openapi_schema["security"]
        assert any("ApiKeyAuth" in s for s in security)

    def test_schema_has_exactly_eight_operations(self, openapi_schema):
        """Schema defines exactly 8 operations (ChatGPT Actions)."""
        operations = []
        for path_item in openapi_schema.get("paths", {}).values():
            for method_def in path_item.values():
                if isinstance(method_def, dict) and "operationId" in method_def:
                    operations.append(method_def["operationId"])
        assert len(operations) == 8

    def test_all_operation_ids_present(self, openapi_schema):
        """All 8 expected operationIds are defined."""
        expected = {
            "getChapterContent",
            "getNextChapter",
            "getChapterQuiz",
            "submitQuiz",
            "getUserProgress",
            "getUserStreak",
            "searchContent",
            "checkAccess",
        }
        actual = set()
        for path_item in openapi_schema.get("paths", {}).values():
            for method_def in path_item.values():
                if isinstance(method_def, dict) and "operationId" in method_def:
                    actual.add(method_def["operationId"])
        assert expected == actual


# ──────────────────────────────────────────────────────────────────────────────
# US1: Chapter Learning — getChapterContent + getNextChapter
# ──────────────────────────────────────────────────────────────────────────────


class TestUS1ChapterContract:
    """Contract tests for US1: Chapter Learning operations."""

    def test_get_chapter_content_path_matches_backend(self, openapi_schema, fastapi_routes):
        """getChapterContent path /chapters/{chapter_id} has a matching backend route."""
        assert "/chapters/{chapter_id}" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/chapters/{chapter_id}"]["get"]
        assert op["operationId"] == "getChapterContent"
        # Verify backend has this route
        assert ("/chapters/{chapter_id}", "GET") in fastapi_routes

    def test_get_chapter_content_has_chapter_id_param(self, openapi_schema):
        """getChapterContent requires chapter_id path parameter."""
        params = openapi_schema["paths"]["/chapters/{chapter_id}"]["get"]["parameters"]
        path_params = [p for p in params if p["in"] == "path" and p["name"] == "chapter_id"]
        assert len(path_params) == 1
        assert path_params[0]["required"] is True
        assert path_params[0]["schema"]["type"] == "string"
        assert path_params[0]["schema"]["format"] == "uuid"

    def test_get_chapter_content_response_schema(self, openapi_schema):
        """getChapterContent 200 response references ChapterContent schema."""
        resp = openapi_schema["paths"]["/chapters/{chapter_id}"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/ChapterContent"

    def test_chapter_content_schema_has_required_fields(self, openapi_schema):
        """ChapterContent schema has all expected fields."""
        schema = openapi_schema["components"]["schemas"]["ChapterContent"]
        expected_fields = {"id", "title", "content", "content_type", "order", "estimated_minutes", "is_premium", "version"}
        actual_fields = set(schema["properties"].keys())
        assert expected_fields == actual_fields

    def test_get_next_chapter_path_matches_backend(self, openapi_schema, fastapi_routes):
        """getNextChapter path /chapters/{chapter_id}/next has a matching backend route."""
        assert "/chapters/{chapter_id}/next" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/chapters/{chapter_id}/next"]["get"]
        assert op["operationId"] == "getNextChapter"
        assert ("/chapters/{chapter_id}/next", "GET") in fastapi_routes

    def test_get_next_chapter_response_schema(self, openapi_schema):
        """getNextChapter 200 response references NextChapterResponse schema."""
        resp = openapi_schema["paths"]["/chapters/{chapter_id}/next"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/NextChapterResponse"

    def test_next_chapter_response_has_chapter_and_message(self, openapi_schema):
        """NextChapterResponse has chapter and message fields."""
        schema = openapi_schema["components"]["schemas"]["NextChapterResponse"]
        assert "chapter" in schema["properties"]
        assert "message" in schema["properties"]


# ──────────────────────────────────────────────────────────────────────────────
# US2: Quiz Taking — getChapterQuiz + submitQuiz
# ──────────────────────────────────────────────────────────────────────────────


class TestUS2QuizContract:
    """Contract tests for US2: Quiz Taking operations."""

    def test_get_chapter_quiz_path_matches_backend(self, openapi_schema, fastapi_routes):
        """getChapterQuiz path /chapters/{chapter_id}/quiz has a matching backend route."""
        assert "/chapters/{chapter_id}/quiz" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/chapters/{chapter_id}/quiz"]["get"]
        assert op["operationId"] == "getChapterQuiz"
        assert ("/chapters/{chapter_id}/quiz", "GET") in fastapi_routes

    def test_get_chapter_quiz_response_schema(self, openapi_schema):
        """getChapterQuiz 200 response references QuizResponse schema."""
        resp = openapi_schema["paths"]["/chapters/{chapter_id}/quiz"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/QuizResponse"

    def test_quiz_response_has_questions_array(self, openapi_schema):
        """QuizResponse has questions array with expected sub-fields."""
        schema = openapi_schema["components"]["schemas"]["QuizResponse"]
        assert "questions" in schema["properties"]
        assert schema["properties"]["questions"]["type"] == "array"

    def test_submit_quiz_path_matches_backend(self, openapi_schema, fastapi_routes):
        """submitQuiz path /quizzes/{quiz_id}/submit has a matching backend route."""
        assert "/quizzes/{quiz_id}/submit" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/quizzes/{quiz_id}/submit"]["post"]
        assert op["operationId"] == "submitQuiz"
        assert ("/quizzes/{quiz_id}/submit", "POST") in fastapi_routes

    def test_submit_quiz_requires_user_id_header(self, openapi_schema):
        """submitQuiz requires X-User-ID header parameter."""
        params = openapi_schema["paths"]["/quizzes/{quiz_id}/submit"]["post"]["parameters"]
        user_id_params = [p for p in params if p["name"] == "X-User-ID"]
        assert len(user_id_params) == 1
        assert user_id_params[0]["in"] == "header"
        assert user_id_params[0]["required"] is True

    def test_submit_quiz_has_request_body(self, openapi_schema):
        """submitQuiz has a request body referencing QuizSubmission."""
        body = openapi_schema["paths"]["/quizzes/{quiz_id}/submit"]["post"]["requestBody"]
        assert body["required"] is True
        schema_ref = body["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/QuizSubmission"

    def test_submit_quiz_response_schema(self, openapi_schema):
        """submitQuiz 200 response references QuizResult schema."""
        resp = openapi_schema["paths"]["/quizzes/{quiz_id}/submit"]["post"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/QuizResult"

    def test_quiz_result_has_score_and_feedback(self, openapi_schema):
        """QuizResult schema has score, passed, and per_question_feedback fields."""
        schema = openapi_schema["components"]["schemas"]["QuizResult"]
        assert "score" in schema["properties"]
        assert "passed" in schema["properties"]
        assert "per_question_feedback" in schema["properties"]


# ──────────────────────────────────────────────────────────────────────────────
# US3: Progress Tracking — getUserProgress + getUserStreak
# ──────────────────────────────────────────────────────────────────────────────


class TestUS3ProgressContract:
    """Contract tests for US3: Progress Tracking operations."""

    def test_get_user_progress_path_matches_backend(self, openapi_schema, fastapi_routes):
        """getUserProgress path /users/{user_id}/progress has a matching backend route."""
        assert "/users/{user_id}/progress" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/users/{user_id}/progress"]["get"]
        assert op["operationId"] == "getUserProgress"
        assert ("/users/{user_id}/progress", "GET") in fastapi_routes

    def test_get_user_progress_response_schema(self, openapi_schema):
        """getUserProgress 200 response references OverallProgressResponse."""
        resp = openapi_schema["paths"]["/users/{user_id}/progress"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/OverallProgressResponse"

    def test_overall_progress_has_completion_percentage(self, openapi_schema):
        """OverallProgressResponse has overall_completion_percentage field."""
        schema = openapi_schema["components"]["schemas"]["OverallProgressResponse"]
        assert "overall_completion_percentage" in schema["properties"]

    def test_get_user_streak_path_matches_backend(self, openapi_schema, fastapi_routes):
        """getUserStreak path /users/{user_id}/streak has a matching backend route."""
        assert "/users/{user_id}/streak" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/users/{user_id}/streak"]["get"]
        assert op["operationId"] == "getUserStreak"
        assert ("/users/{user_id}/streak", "GET") in fastapi_routes

    def test_get_user_streak_response_schema(self, openapi_schema):
        """getUserStreak 200 response references StreakResponse."""
        resp = openapi_schema["paths"]["/users/{user_id}/streak"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/StreakResponse"

    def test_streak_response_has_streak_fields(self, openapi_schema):
        """StreakResponse has current_streak, longest_streak, last_activity_date."""
        schema = openapi_schema["components"]["schemas"]["StreakResponse"]
        assert "current_streak" in schema["properties"]
        assert "longest_streak" in schema["properties"]
        assert "last_activity_date" in schema["properties"]


# ──────────────────────────────────────────────────────────────────────────────
# US4: Content Search — searchContent
# ──────────────────────────────────────────────────────────────────────────────


class TestUS4SearchContract:
    """Contract tests for US4: Content Search operation."""

    def test_search_content_path_matches_backend(self, openapi_schema, fastapi_routes):
        """searchContent path /search has a matching backend route."""
        assert "/search" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/search"]["get"]
        assert op["operationId"] == "searchContent"
        assert ("/search", "GET") in fastapi_routes

    def test_search_content_requires_query_param(self, openapi_schema):
        """searchContent requires q query parameter."""
        params = openapi_schema["paths"]["/search"]["get"]["parameters"]
        q_params = [p for p in params if p["name"] == "q"]
        assert len(q_params) == 1
        assert q_params[0]["in"] == "query"
        assert q_params[0]["required"] is True

    def test_search_content_has_pagination_params(self, openapi_schema):
        """searchContent supports page and page_size query parameters."""
        params = openapi_schema["paths"]["/search"]["get"]["parameters"]
        param_names = {p["name"] for p in params}
        assert "page" in param_names
        assert "page_size" in param_names

    def test_search_content_has_course_id_filter(self, openapi_schema):
        """searchContent supports optional course_id filter."""
        params = openapi_schema["paths"]["/search"]["get"]["parameters"]
        course_params = [p for p in params if p["name"] == "course_id"]
        assert len(course_params) == 1
        assert course_params[0]["required"] is False

    def test_search_response_schema(self, openapi_schema):
        """searchContent 200 response references SearchResponse."""
        resp = openapi_schema["paths"]["/search"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/SearchResponse"

    def test_search_response_has_results_array(self, openapi_schema):
        """SearchResponse has results array with relevance_score."""
        schema = openapi_schema["components"]["schemas"]["SearchResponse"]
        assert "results" in schema["properties"]
        assert schema["properties"]["results"]["type"] == "array"
        result_props = schema["properties"]["results"]["items"]["properties"]
        assert "relevance_score" in result_props

    def test_search_query_constraints(self, openapi_schema):
        """Search query parameter has minLength and maxLength constraints."""
        params = openapi_schema["paths"]["/search"]["get"]["parameters"]
        q_param = next(p for p in params if p["name"] == "q")
        assert q_param["schema"].get("minLength") == 1
        assert q_param["schema"].get("maxLength") == 200


# ──────────────────────────────────────────────────────────────────────────────
# US5: Access Control — checkAccess
# ──────────────────────────────────────────────────────────────────────────────


class TestUS5AccessContract:
    """Contract tests for US5: Premium Access Control operation."""

    def test_check_access_path_matches_backend(self, openapi_schema, fastapi_routes):
        """checkAccess path /access/check has a matching backend route."""
        assert "/access/check" in openapi_schema["paths"]
        op = openapi_schema["paths"]["/access/check"]["get"]
        assert op["operationId"] == "checkAccess"
        assert ("/access/check", "GET") in fastapi_routes

    def test_check_access_requires_user_id_param(self, openapi_schema):
        """checkAccess requires user_id query parameter."""
        params = openapi_schema["paths"]["/access/check"]["get"]["parameters"]
        uid_params = [p for p in params if p["name"] == "user_id"]
        assert len(uid_params) == 1
        assert uid_params[0]["in"] == "query"
        assert uid_params[0]["required"] is True

    def test_check_access_requires_chapter_id_param(self, openapi_schema):
        """checkAccess requires chapter_id query parameter."""
        params = openapi_schema["paths"]["/access/check"]["get"]["parameters"]
        cid_params = [p for p in params if p["name"] == "chapter_id"]
        assert len(cid_params) == 1
        assert cid_params[0]["in"] == "query"
        assert cid_params[0]["required"] is True

    def test_check_access_response_schema(self, openapi_schema):
        """checkAccess 200 response references AccessDecision."""
        resp = openapi_schema["paths"]["/access/check"]["get"]["responses"]["200"]
        schema_ref = resp["content"]["application/json"]["schema"]["$ref"]
        assert schema_ref == "#/components/schemas/AccessDecision"

    def test_access_decision_has_upgrade_prompt(self, openapi_schema):
        """AccessDecision has allowed, user_tier, and upgrade_prompt fields."""
        schema = openapi_schema["components"]["schemas"]["AccessDecision"]
        assert "allowed" in schema["properties"]
        assert "user_tier" in schema["properties"]
        assert "upgrade_prompt" in schema["properties"]

    def test_access_decision_upgrade_prompt_structure(self, openapi_schema):
        """upgrade_prompt has required_tier, benefits, price, cta_text."""
        schema = openapi_schema["components"]["schemas"]["AccessDecision"]
        prompt_props = schema["properties"]["upgrade_prompt"]["properties"]
        assert "required_tier" in prompt_props
        assert "benefits" in prompt_props
        assert "price" in prompt_props
        assert "cta_text" in prompt_props


# ──────────────────────────────────────────────────────────────────────────────
# Cross-Cutting: Error Response + Description Limits
# ──────────────────────────────────────────────────────────────────────────────


class TestCrossCuttingContract:
    """Cross-cutting contract validations."""

    def test_error_response_schema_defined(self, openapi_schema):
        """ErrorResponse schema is defined in components."""
        assert "ErrorResponse" in openapi_schema["components"]["schemas"]
        schema = openapi_schema["components"]["schemas"]["ErrorResponse"]
        assert "error" in schema["properties"]
        assert "message" in schema["properties"]

    def test_all_descriptions_under_300_chars(self, openapi_schema):
        """All operation descriptions are under 300 characters (ChatGPT limit)."""
        for path, path_item in openapi_schema.get("paths", {}).items():
            for method, op_def in path_item.items():
                if isinstance(op_def, dict) and "description" in op_def:
                    desc = op_def["description"]
                    assert len(desc) <= 300, (
                        f"{op_def.get('operationId', path)} description is {len(desc)} chars (max 300)"
                    )

    def test_all_operations_have_responses(self, openapi_schema):
        """Every operation defines at least a 200 response."""
        for path, path_item in openapi_schema.get("paths", {}).items():
            for method, op_def in path_item.items():
                if isinstance(op_def, dict) and "operationId" in op_def:
                    assert "responses" in op_def, f"{op_def['operationId']} missing responses"
                    assert "200" in op_def["responses"], f"{op_def['operationId']} missing 200 response"
