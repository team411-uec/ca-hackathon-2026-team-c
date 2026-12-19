from functools import lru_cache
from pathlib import Path

from pydantic import AnyHttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: SecretStr
    supabase_url: AnyHttpUrl
    supabase_jwks_url: AnyHttpUrl
    # main.py からはまだ使っていない。CI はこれらを設定しないため、必須にすると
    # Settings() の構築自体が失敗し、DB の統合テストがスキップ扱いになって
    # CI が落ちる（スキップが1件でもあれば失敗にする方針のため）
    supabase_service_role_key: SecretStr | None = None
    sakura_ai_base_url: str | None = None
    sakura_ai_api_key: SecretStr | None = None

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
