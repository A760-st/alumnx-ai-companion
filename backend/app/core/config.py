from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    gemini_api_key: str = ""
    gemini_primary_model: str = "gemini-helium"
    gemini_fallback_model: str = "gemini-4-hydrogen"
    gemini_chat_model: str = "gemini-helium"
    gemini_embedding_model: str = "text-embedding-004"

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    database_url: str = "sqlite:///./alumnx_dev.db"

    alumnx_mcp_url: str = ""
    alumnx_mcp_timeout_seconds: int = 20

    max_upload_size_mb: int = 10
    rate_limit_per_minute: int = 60
    jwt_secret: str = "dev-secret-change-in-production"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
