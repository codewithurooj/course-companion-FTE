"""
Application configuration using Pydantic Settings.
Loads from environment variables and .env file.
"""
from functools import lru_cache
from typing import Any

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Application
    environment: str = "development"
    debug: bool = False
    app_version: str = "0.1.0"

    # Database
    database_url: str

    # Cloudflare R2
    r2_account_id: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str

    # ChatGPT App Integration
    chatgpt_api_key: str = ""

    # CORS — stored as string, parsed via property
    cors_origins_str: str = "http://localhost:3000"

    # Content streaming threshold in KB (default 500KB)
    content_streaming_threshold_kb: int = 500

    # Anthropic API (Phase 2 premium features)
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5-20250929"

    # Token pricing (USD per token)
    llm_input_token_cost: float = 0.000003
    llm_output_token_cost: float = 0.000015

    # Cost ceiling defaults (USD)
    default_pro_monthly_limit: float = 5.00
    default_team_monthly_limit: float = 20.00

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins string into list."""
        if not self.cors_origins_str:
            return []
        return [origin.strip() for origin in self.cors_origins_str.split(",") if origin.strip()]

    @property
    def content_streaming_threshold_bytes(self) -> int:
        """Return streaming threshold in bytes."""
        return self.content_streaming_threshold_kb * 1024


@lru_cache
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
