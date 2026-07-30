from functools import lru_cache
from typing import Literal, Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "TaskHub API"
    app_version: str = "0.1.0"
    app_env: Literal["local", "test", "production"] = "local"
    debug: bool = False
    database_url: str = ""

    @model_validator(mode="after")
    def validate_database_url(self) -> Self:
        if not self.database_url:
            raise ValueError("DATABASE_URL must be set")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()