"""JWKS 取得クライアントの設定テスト。"""

import base64
import json
from io import BytesIO
from types import SimpleNamespace
from typing import Any
from urllib.request import Request

import jwt.api_jwk as jwt_api_jwk
import jwt.jwk_set_cache as jwt_jwk_set_cache
import jwt.jwks_client as jwt_jwks_client
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import HTTPException
from jwt.exceptions import PyJWKClientError, PyJWKSetError

import server.shared.auth as auth
from server.config import Settings


class FakeClock:
    """JWKS キャッシュと鍵更新の経過時間を制御する時計。"""

    def __init__(self) -> None:
        self.current_time = 1000.0

    def monotonic(self) -> float:
        """テストで固定した単調増加時刻を返す。"""
        return self.current_time

    def advance(self, seconds: float) -> None:
        """テスト時刻を指定秒数だけ進める。"""
        self.current_time += seconds


def _settings() -> Settings:
    """JWKS クライアントのテスト用設定を作る。"""
    return Settings(
        database_url="postgresql://localhost/test",
        supabase_url="http://127.0.0.1:54321",
        supabase_jwks_url="http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
        _env_file=None,
    )


def _jwk(kid: str) -> dict[str, str]:
    """指定した鍵 ID を持つ、テスト用の ES256 公開鍵を作る。"""
    public_numbers = ec.generate_private_key(ec.SECP256R1()).public_key().public_numbers()

    def encode_coordinate(value: int) -> str:
        raw = value.to_bytes(32, byteorder="big")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    return {
        "kty": "EC",
        "crv": "P-256",
        "x": encode_coordinate(public_numbers.x),
        "y": encode_coordinate(public_numbers.y),
        "use": "sig",
        "alg": "ES256",
        "kid": kid,
    }


def _token_with_kid(kid: str) -> str:
    """署名鍵の検索に必要な `kid` を含むテスト用 JWT を作る。"""

    def encode_part(value: dict[str, str]) -> str:
        raw = json.dumps(value, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    header = encode_part({"alg": "ES256", "kid": kid})
    payload = encode_part({"sub": "test-user"})
    signature = base64.urlsafe_b64encode(b"test-signature").rstrip(b"=").decode("ascii")
    return f"{header}.{payload}.{signature}"


def _install_jwks_responses(
    monkeypatch: pytest.MonkeyPatch,
    responses: list[dict[str, list[dict[str, str]]]],
) -> list[tuple[Request, float | None]]:
    """PyJWKClient の HTTP 通信を、順番に返す偽応答へ差し替える。"""
    queued_responses = iter(responses)
    requests: list[tuple[Request, float | None]] = []

    class FakeOpener:
        def open(self, request: Request, timeout: float | None = None) -> BytesIO:
            requests.append((request, timeout))
            return BytesIO(json.dumps(next(queued_responses)).encode("utf-8"))

    opener = FakeOpener()
    monkeypatch.setattr(
        jwt_jwks_client.urllib.request,
        "build_opener",
        lambda *_handlers: opener,
    )
    return requests


def _install_raw_jwks_response(
    monkeypatch: pytest.MonkeyPatch,
    body: bytes,
) -> None:
    """JWKS取得時に、JSON以外またはJSON配列の生レスポンスを返す。"""

    class FakeOpener:
        def open(self, _request: Request, timeout: float | None = None) -> BytesIO:
            assert timeout == 5
            return BytesIO(body)

    opener = FakeOpener()
    monkeypatch.setattr(
        jwt_jwks_client.urllib.request,
        "build_opener",
        lambda *_handlers: opener,
    )


def _install_fake_clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    """PyJWT のキャッシュとクールダウンで共通のテスト時計を使う。"""
    clock = FakeClock()
    fake_time = SimpleNamespace(monotonic=clock.monotonic)
    monkeypatch.setattr(jwt_jwks_client, "time", fake_time)
    monkeypatch.setattr(jwt_jwk_set_cache, "time", fake_time)
    monkeypatch.setattr(jwt_api_jwk, "time", fake_time)
    return clock


def test_create_jwks_client_uses_configured_url_and_refresh_policy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWKS の取得先、タイムアウト、キャッシュ期間、鍵更新の制限を設定どおり使う。
    captured: dict[str, Any] = {}

    class FakePyJWKClient:
        def __init__(self, uri: str, **kwargs: Any) -> None:
            captured["uri"] = uri
            captured.update(kwargs)

    monkeypatch.setattr(auth, "SupabaseJWKClient", FakePyJWKClient)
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
    assert error.value.detail == "Authentication keys unavailable"


@pytest.mark.parametrize(
    "body",
    [
        b"<html>upstream error</html>",
        b"[]",
        b'{"keys": []}',
        b'{"keys": [{}]}',
    ],
)
def test_get_signing_key_returns_503_for_invalid_jwks_payload(
    body: bytes,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JSONを解析できない応答やJWKSオブジェクトでない応答は一時障害503にする。
    _install_raw_jwks_response(monkeypatch, body)
    client = auth.create_jwks_client(_settings())

    with pytest.raises(HTTPException) as error:
        auth.get_signing_key(_token_with_kid("test-key"), client)

    assert error.value.status_code == 503
    assert error.value.detail == "Authentication keys unavailable"


def test_jwks_client_reuses_cached_keys_before_cache_expires(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 5分の有効期間内は、2回目以降の鍵取得でJWKSを再ダウンロードしない。
    clock = _install_fake_clock(monkeypatch)
    key = _jwk("key-1")
    requests = _install_jwks_responses(monkeypatch, [{"keys": [key]}])
    client = auth.create_jwks_client(_settings())

    assert client.get_signing_key_from_jwt(_token_with_kid("key-1")).key_id == "key-1"
    clock.advance(299)
    assert client.get_signing_key_from_jwt(_token_with_kid("key-1")).key_id == "key-1"

    assert len(requests) == 1


def test_jwks_client_refetches_keys_after_cache_expires(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 5分を過ぎたキャッシュは使わず、更新されたJWKSから新しい鍵を取得する。
    clock = _install_fake_clock(monkeypatch)
    old_key = _jwk("old-key")
    new_key = _jwk("new-key")
    requests = _install_jwks_responses(
        monkeypatch,
        [{"keys": [old_key]}, {"keys": [new_key]}],
    )
    client = auth.create_jwks_client(_settings())

    assert client.get_signing_key_from_jwt(_token_with_kid("old-key")).key_id == "old-key"
    clock.advance(301)
    assert client.get_signing_key_from_jwt(_token_with_kid("new-key")).key_id == "new-key"

    assert len(requests) == 2


def test_jwks_client_refreshes_for_unknown_kid_after_cooldown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 未知の鍵IDは30秒間の再取得制限後にJWKSを更新し、新しい鍵を見つける。
    clock = _install_fake_clock(monkeypatch)
    old_key = _jwk("old-key")
    new_key = _jwk("new-key")
    requests = _install_jwks_responses(
        monkeypatch,
        [{"keys": [old_key]}, {"keys": [new_key]}],
    )
    client = auth.create_jwks_client(_settings())

    assert client.get_signing_key_from_jwt(_token_with_kid("old-key")).key_id == "old-key"
    clock.advance(29)
    with pytest.raises(PyJWKClientError):
        client.get_signing_key_from_jwt(_token_with_kid("new-key"))
    assert len(requests) == 1

    clock.advance(1)
    assert client.get_signing_key_from_jwt(_token_with_kid("new-key")).key_id == "new-key"
    assert len(requests) == 2
