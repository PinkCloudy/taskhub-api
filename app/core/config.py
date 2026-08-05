from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "TaskHub API"
    app_version: str = "0.1.0"
    app_env: Literal["local", "test", "production"] = "local"
    debug: bool = False

    database_url: str = ""

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_cache_enabled: bool = True
    task_cache_ttl_seconds: int = 60

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True
    email_from: str = ""

    @model_validator(mode="after")
    def validate_required_settings(self) -> Self:
        if not self.database_url:
            raise ValueError("DATABASE_URL must be set")

        if not self.jwt_secret_key:
            raise ValueError("JWT_SECRET_KEY must be set")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
