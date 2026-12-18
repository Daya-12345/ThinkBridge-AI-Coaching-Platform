"""Application environment configuration."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables and .env."""

    app_name: str = "ThinkBridge API"
    environment: str = "development"
    database_url: str = "sqlite:///./thinkbridge.db"
    jwt_secret_key: str = "thinkbridge-dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    ai_provider: str = "mock"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_timeout_seconds: float = 30.0
    groq_max_retries: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins(self) -> list[str]:
        """Return parsed CORS origins list."""
        return [origin.strip() for origin in self.frontend_origins.split(",") if origin.strip()]

    @property
    def ai_mode(self) -> str:
        """Return active AI provider mode ('groq' or 'mock')."""
        provider = self.ai_provider.strip().lower()
        return "groq" if provider == "groq" else "mock"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
