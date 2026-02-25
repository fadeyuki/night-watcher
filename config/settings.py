"""Configuration management for Night-Watcher."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Service Configuration
    service_host: str = Field(default="0.0.0.0", description="Host to bind the service")
    service_port: int = Field(default=8000, description="Port to bind the service")
    log_level: str = Field(default="info", description="Logging level")

    # LLM Configuration
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    llm_model: str = Field(default="claude-sonnet-4-6", description="LLM model to use")

    # Vector Database
    vector_db_type: str = Field(default="chromadb", description="Vector DB backend")
    vector_db_path: str = Field(default="./data/vectors", description="Vector DB path")
    qdrant_url: str = Field(default="", description="Qdrant URL (if using Qdrant)")

    # Structured Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/night-watcher.db",
        description="Database URL",
    )

    # Slack Integration
    slack_bot_token: str = Field(default="", description="Slack bot token")
    slack_signing_secret: str = Field(default="", description="Slack signing secret")

    # Feishu Integration
    feishu_app_id: str = Field(default="", description="Feishu app ID")
    feishu_app_secret: str = Field(default="", description="Feishu app secret")

    # Sentry Integration
    sentry_webhook_secret: str = Field(default="", description="Sentry webhook secret")

    # DAP Configuration
    dap_timeout: int = Field(default=30, description="DAP timeout in seconds")

    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.log_level.lower() in ("warning", "error", "critical")


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
