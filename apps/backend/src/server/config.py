from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class YahooSettings(BaseSettings):
    yahoo_client_id: SecretStr | None = None

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )


class Settings(YahooSettings):
    database_url: SecretStr


@lru_cache
def get_settings() -> Settings:
    return Settings()
