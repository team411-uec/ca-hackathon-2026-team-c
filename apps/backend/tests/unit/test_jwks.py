"""JWKS 取得クライアントの設定テスト。"""

from typing import Any

import pytest
import server.shared.auth as auth
from fastapi import HTTPException
from jwt.exceptions import PyJWKSetError

from server.config import Settings


def test_create_jwks_client_uses_configured_url_and_refresh_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWKS の取得先、タイムアウト、キャッシュ期間、鍵更新の制限を設定どおり使う。
    captured: dict[str, Any] = {}

    class FakePyJWKClient:
        def __init__(self, uri: str, **kwargs: Any) -> None:
            captured["uri"] = uri
            captured.update(kwargs)

    monkeypatch.setattr(auth, "PyJWKClient", FakePyJWKClient)
    settings = Settings(
        database_url="postgresql://localhost/test",
        supabase_url="http://127.0.0.1:54321",
        supabase_jwks_url="http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
        _env_file=None,
    )

    client = auth.create_jwks_client(settings)

    assert isinstance(client, FakePyJWKClient)
    assert captured == {
        "uri": "http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
        "cache_jwk_set": True,
        "lifespan": 300,
        "timeout": 5,
        "cooldown_duration": 30,
    }


def test_get_signing_key_returns_503_when_jwks_has_no_usable_keys() -> None:
    # 使える鍵を含まない JWKS はトークン不正と断定せず、一時的な検証不能として返す。
    class FakePyJWKClient:
        def get_signing_key_from_jwt(self, token: str) -> None:
            assert token == "test-token"
            raise PyJWKSetError("The JWKS contains no usable keys")

    with pytest.raises(HTTPException) as error:
        auth.get_signing_key("test-token", FakePyJWKClient())

    assert error.value.status_code == 503
