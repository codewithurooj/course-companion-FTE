"""
Unit tests for application configuration.
TDD: Tests for Settings, CORS parsing, validation.
"""
import os
import pytest
from unittest.mock import patch

from src.config import Settings, get_settings

# Minimal required fields for creating a Settings instance in isolation
_REQUIRED = dict(
    database_url="postgresql+asyncpg://test:test@localhost/db",
    r2_account_id="test",
    r2_access_key_id="test",
    r2_secret_access_key="test",
    r2_bucket_name="test",
)

# Env vars set by conftest that we need to clear for isolation tests
_CONFTEST_VARS = [
    "ENVIRONMENT", "DEBUG", "APP_VERSION", "DATABASE_URL",
    "R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET_NAME", "CORS_ORIGINS_STR",
]


def _clean_env():
    """Return a dict that removes conftest env vars."""
    return {k: "" for k in _CONFTEST_VARS}


class TestCorsOriginsParsing:
    """Test CORS origins parsing from string."""

    def test_parses_comma_separated_string(self, test_settings):
        """Comma-separated string parsed into list."""
        origins = test_settings.cors_origins
        assert isinstance(origins, list)
        assert "http://localhost:3000" in origins
        assert "https://chat.openai.com" in origins

    def test_handles_single_origin(self):
        """Single origin returns list with one item."""
        settings = Settings(**_REQUIRED, cors_origins_str="http://localhost:3000")
        assert settings.cors_origins == ["http://localhost:3000"]

    def test_handles_empty_string(self):
        """Empty string returns empty list."""
        settings = Settings(**_REQUIRED, cors_origins_str="")
        assert settings.cors_origins == []

    def test_strips_whitespace(self):
        """Whitespace around origins is stripped."""
        settings = Settings(**_REQUIRED, cors_origins_str=" http://a.com , http://b.com ")
        assert settings.cors_origins == ["http://a.com", "http://b.com"]


class TestSettingsDefaults:
    """Test default configuration values."""

    def test_environment_defaults_to_development(self):
        """When no ENVIRONMENT env var, defaults to 'development'."""
        env_overrides = {k: os.environ.get(k, "") for k in _CONFTEST_VARS}
        with patch.dict(os.environ, {}, clear=False):
            # Remove conftest env vars temporarily
            for k in _CONFTEST_VARS:
                os.environ.pop(k, None)
            try:
                get_settings.cache_clear()
                settings = Settings(**_REQUIRED, _env_file=None)
                assert settings.environment == "development"
            finally:
                # Restore
                for k, v in env_overrides.items():
                    if v:
                        os.environ[k] = v

    def test_debug_defaults_to_false(self):
        settings = Settings(**_REQUIRED)
        assert settings.debug is False

    def test_app_version_defaults(self):
        """When no APP_VERSION env var, defaults to '0.1.0'."""
        env_overrides = {k: os.environ.get(k, "") for k in _CONFTEST_VARS}
        with patch.dict(os.environ, {}, clear=False):
            for k in _CONFTEST_VARS:
                os.environ.pop(k, None)
            try:
                get_settings.cache_clear()
                settings = Settings(**_REQUIRED, _env_file=None)
                assert settings.app_version == "0.1.0"
            finally:
                for k, v in env_overrides.items():
                    if v:
                        os.environ[k] = v


class TestSettingsValidation:
    """Test settings validation for required fields."""

    def test_missing_database_url_raises_error(self):
        """Missing DATABASE_URL raises ValidationError."""
        saved = os.environ.pop("DATABASE_URL", None)
        try:
            get_settings.cache_clear()
            with pytest.raises(Exception):
                Settings(
                    r2_account_id="test",
                    r2_access_key_id="test",
                    r2_secret_access_key="test",
                    r2_bucket_name="test",
                    _env_file=None,
                )
        finally:
            if saved:
                os.environ["DATABASE_URL"] = saved

    def test_missing_r2_credentials_raises_error(self):
        """Missing R2 credentials raise ValidationError."""
        saved = {}
        for k in ["R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET_NAME"]:
            saved[k] = os.environ.pop(k, None)
        try:
            get_settings.cache_clear()
            with pytest.raises(Exception):
                Settings(
                    database_url="postgresql+asyncpg://test:test@localhost/db",
                    _env_file=None,
                )
        finally:
            for k, v in saved.items():
                if v:
                    os.environ[k] = v

    def test_settings_loads_from_env(self, test_settings):
        """Settings loads values from environment variables."""
        assert test_settings.environment == "test"
        assert test_settings.database_url == "postgresql+asyncpg://test:test@localhost:5432/testdb"

    def test_type_coercion_string_to_bool(self):
        """String 'true' coerced to bool True."""
        settings = Settings(**_REQUIRED, debug="true")
        assert settings.debug is True
