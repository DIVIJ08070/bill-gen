"""Application settings, loaded from environment / .env file."""
from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Billing Backend"
    app_version: str = "1.0.0"
    debug: bool = True

    # Database — MySQL by default (async via asyncmy).
    # SQLite is still supported: "sqlite+aiosqlite:///./billing.db".
    database_url: str = (
        "mysql+asyncmy://billing_user:billing_dev_pw@127.0.0.1:3306/billing?charset=utf8mb4"
    )

    # Security
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # CORS
    cors_origins: str = "*"

    # Storage
    storage_dir: str = "src/storage"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def cors_origin_list(self) -> List[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @field_validator("access_token_expire_minutes", mode="before")
    @classmethod
    def _parse_int(cls, v):
        if isinstance(v, str) and v.strip():
            return int(v)
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
