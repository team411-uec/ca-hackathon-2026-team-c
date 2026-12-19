"""HTTPリクエストからJWT認証とJWKS障害応答を確認するテスト。"""

import asyncio
import json
import time
from collections.abc import AsyncIterator, Iterator
from io import BytesIO
from typing import cast
from urllib.error import URLError
from urllib.request import Request
from uuid import UUID

import jwt
import jwt.jwks_client as jwt_jwks_client
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from jwt.algorithms import ECAlgorithm

import server.shared.auth as auth
from server.config import Settings
from server.main import create_app
from server.modules.account.ports import AccountAdapters
from server.shared.db import Connection, get_db
from tests.fakes.account import FakeUserRepository

USER_ID = UUID("d9428888-122b-11e1-b85c-61cd3cbb3210")
ISSUER = "http://127.0.0.1:54321/auth/v1"
AUDIENCE = "authenticated"
KEY_ID = "http-test-key"


class FakeOpener:
    """PyJWKClientのHTTP応答を固定値または通信エラーに置き換える。"""

    def __init__(self, body: bytes | None = None, error: Exception | None = None) -> None:
        self.body = body
        self.error = error

    def open(self, _request: Request, timeout: float | None = None) -> BytesIO:
        """JWKSのJSONを返すか、設定された通信エラーを送出する。"""
        assert timeout == 5
        if self.error is not None:
            raise self.error
        return BytesIO(self.body or b"")


@pytest.fixture
def auth_http_client(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[TestClient, FakeUserRepository]]:
    """DBと認証設定を偽物に差し替えた、HTTPレベルのテストクライアントを作る。"""
    test_app = create_app()
    repository = FakeUserRepository()
    test_app.state.account = AccountAdapters(users=lambda _connection: repository)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    monkeypatch.setattr(auth, "get_settings", _settings)

    with TestClient(
        test_app,
        backend_options={"loop_factory": asyncio.SelectorEventLoop},
    ) as client:
        yield client, repository


def _settings() -> Settings:
    """HTTP認証テストで使う固定のSupabase設定を返す。"""
    return Settings(
        database_url="postgresql://localhost/test",
        supabase_url="http://127.0.0.1:54321",
        supabase_jwks_url="http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
        _env_file=None,
    )


def _key_pair() -> tuple[ec.EllipticCurvePrivateKey, dict[str, str]]:
    """HTTP JWTテスト用のES256署名鍵と公開JWKS鍵を作る。"""
    private_key = ec.generate_private_key(ec.SECP256R1())
    jwk = cast(dict[str, str], json.loads(ECAlgorithm.to_jwk(private_key.public_key())))
    jwk.update({"kid": KEY_ID, "alg": "ES256", "use": "sig"})
    return private_key, jwk


def _token(
    private_key: ec.EllipticCurvePrivateKey,
    *,
    algorithm: str = "ES256",
    include_kid: bool = True,
    subject: str = str(USER_ID),
) -> str:
    """テスト条件に応じたclaimとヘッダーを持つJWTを署名する。"""
    headers = {"kid": KEY_ID} if include_kid else {}
    return jwt.encode(
        {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "exp": int(time.time()) + 60,
            "sub": subject,
            "is_anonymous": True,
        },
        private_key,
        algorithm=algorithm,
        headers=headers,
    )


def _stub_jwks(
    monkeypatch: pytest.MonkeyPatch,
    *,
    body: bytes | None = None,
    error: Exception | None = None,
) -> None:
    """PyJWKClientが取得するJWKS応答をネットワークなしで差し替える。"""
    opener = FakeOpener(body, error)
    monkeypatch.setattr(
        jwt_jwks_client.urllib.request,
        "build_opener",
        lambda *_handlers: opener,
    )
    monkeypatch.setattr(
        auth,
        "get_jwks_client",
        lambda: auth.create_jwks_client(_settings()),
    )


def _jwks_body(key: dict[str, str]) -> bytes:
    """公開鍵を含むJWKS JSONをバイト列に変換する。"""
    return json.dumps({"keys": [key]}).encode("utf-8")


def test_get_me_accepts_anonymous_es256_token_and_creates_one_user(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 本物のES256署名をHTTPで検証し、匿名ユーザーのusers行を1つだけ作る。
    client, repository = auth_http_client
    private_key, public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=_jwks_body(public_jwk))
    token = _token(private_key)

    first_response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})
    second_response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert first_response.status_code == second_response.status_code == 200
    assert first_response.json() == second_response.json() == {"id": str(USER_ID)}
    assert repository.created_user_ids == [USER_ID]


def test_get_me_rejects_alg_none_over_http(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 署名なしのalg=noneトークンをHTTP経由で401にする。
    client, _repository = auth_http_client
    _private_key, public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=_jwks_body(public_jwk))
    token = jwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "exp": int(time.time()) + 60, "sub": str(USER_ID)},
        key="",
        algorithm="none",
        headers={"kid": KEY_ID},
    )

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_get_me_rejects_token_without_kid_over_http(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWKSから署名鍵を選べないkidなしトークンを401にする。
    client, _repository = auth_http_client
    private_key, public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=_jwks_body(public_jwk))
    token = _token(private_key, include_kid=False)

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


def test_get_me_rejects_signature_from_another_key_over_http(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 正しいkidでも別の秘密鍵で署名されたJWTは401にする。
    client, _repository = auth_http_client
    _trusted_private_key, trusted_jwk = _key_pair()
    other_private_key, _other_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=_jwks_body(trusted_jwk))
    token = _token(other_private_key)

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 401


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    token=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-", max_size=80
    )
)
def test_arbitrary_token_text_never_returns_server_error(
    token: str,
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWTらしくない文字列も500にせず、認証失敗または一時的な検証不能で返す。
    client, _repository = auth_http_client
    _private_key, public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=_jwks_body(public_jwk))

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code != 500


def test_get_me_returns_503_when_jwks_cannot_be_reached(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWKS通信不能はログアウトを促す401でなく503にする。
    client, _repository = auth_http_client
    private_key, _public_jwk = _key_pair()
    _stub_jwks(monkeypatch, error=URLError("simulated network outage"))
    token = _token(private_key)

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Authentication keys unavailable"}


def test_get_me_returns_503_for_empty_jwks(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 使える鍵のないJWKSは一時的なサーバー障害として503にする。
    client, _repository = auth_http_client
    private_key, _public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=b'{"keys": []}')
    token = _token(private_key)

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Authentication keys unavailable"}


def test_get_me_returns_503_for_non_json_jwks_response(
    auth_http_client: tuple[TestClient, FakeUserRepository],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 200でもHTMLなどJSONでないJWKS応答は認証エラーでなく503にする。
    client, _repository = auth_http_client
    private_key, _public_jwk = _key_pair()
    _stub_jwks(monkeypatch, body=b"<html>upstream error</html>")
    token = _token(private_key)

    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 503
    assert response.json() == {"detail": "Authentication keys unavailable"}
