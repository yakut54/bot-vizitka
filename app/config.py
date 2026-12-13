from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str
    max_bot_token: SecretStr
    max_webhook_secret: SecretStr
    max_api_url: str = "https://platform-api2.max.ru"
    max_api_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    max_owner_chat_id: int = Field(default=0, ge=0)
    data_retention_days: int = Field(default=30, ge=1, le=365)


@lru_cache
def get_settings() -> Settings:
    return Settings()
