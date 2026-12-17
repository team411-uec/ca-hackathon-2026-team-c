from functools import lru_cache
from pathlib import Path

from pydantic import AnyHttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: SecretStr
    supabase_url: AnyHttpUrl
    supabase_jwks_url: AnyHttpUrl

    @property
    def supabase_issuer(self) -> str:
        """Supabase のプロジェクト URL から JWT の issuer を組み立てる。

        Returns
        -------
        str
            `/auth/v1` を付けた issuer URL。
        """
        return f"{str(self.supabase_url).rstrip('/')}/auth/v1"

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
