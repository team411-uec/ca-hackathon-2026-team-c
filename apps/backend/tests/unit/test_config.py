"""バックエンド設定の単体テスト。"""

import pytest
from pydantic import ValidationError

from server.config import Settings


def test_settings_reads_supabase_urls_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Supabase の URL と JWKS URL を環境変数から設定できることを確かめる。
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv(
        "SUPABASE_JWKS_URL",
        "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
    )

    settings = Settings(_env_file=None)

    assert str(settings.supabase_url) == "http://127.0.0.1:54321/"
    assert str(settings.supabase_jwks_url) == (
        "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json"
    )


@pytest.mark.parametrize(
    ("supabase_url", "expected_issuer"),
    [
        ("http://127.0.0.1:54321", "http://127.0.0.1:54321/auth/v1"),
        ("http://127.0.0.1:54321/", "http://127.0.0.1:54321/auth/v1"),
    ],
)
def test_settings_builds_issuer_from_supabase_url(
    monkeypatch: pytest.MonkeyPatch,
    supabase_url: str,
    expected_issuer: str,
) -> None:
    # Supabase URL の末尾スラッシュの有無にかかわらず、JWT の issuer を正しく作る。
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
    monkeypatch.setenv("SUPABASE_URL", supabase_url)
    monkeypatch.setenv(
        "SUPABASE_JWKS_URL",
        "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
    )

    settings = Settings(_env_file=None)

    assert settings.supabase_issuer == expected_issuer


@pytest.mark.parametrize("missing_variable", ["SUPABASE_URL", "SUPABASE_JWKS_URL"])
def test_settings_requires_supabase_auth_urls(
    monkeypatch: pytest.MonkeyPatch,
    missing_variable: str,
) -> None:
    # 認証先や公開鍵の取得先が未設定のまま起動しないことを確かめる。
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/test")
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv(
        "SUPABASE_JWKS_URL",
        "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
    )
    monkeypatch.delenv(missing_variable)

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
