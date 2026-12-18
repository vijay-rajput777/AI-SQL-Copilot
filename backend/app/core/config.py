from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Backend configuration, read from environment variables (and .env for local runs)."""

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    environment: Literal["development", "test", "production"] = "development"

    # Read-only role: the only connection AI-generated SQL ever runs on.
    demo_database_url: SecretStr
    # Application role: conversations, history, saved queries.
    app_database_url: SecretStr

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    query_timeout_ms: int = Field(default=10_000, gt=0, le=60_000)
    max_result_rows: int = Field(default=1_000, gt=0, le=10_000)

    default_ai_provider: Literal["openai", "gemini"] = "openai"
    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.0-flash"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # values come from the environment
