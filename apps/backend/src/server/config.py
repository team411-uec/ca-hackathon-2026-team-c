from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: SecretStr

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )


class RegistrationStorageSettings(BaseSettings):
    """写真保存に使う Supabase の接続設定。"""

    supabase_url: str = ""
    supabase_service_role_key: SecretStr = SecretStr("")

    model_config = Settings.model_config


@lru_cache
def get_settings() -> Settings:
    return Settings()
