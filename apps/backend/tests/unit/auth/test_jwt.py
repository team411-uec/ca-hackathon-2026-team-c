"""JWT の署名と claim 検証テスト。"""

import asyncio
import json
import time
from collections.abc import Callable
from unittest.mock import patch
from uuid import UUID

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePrivateKey
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from fastapi import HTTPException
from fastapi.exception_handlers import http_exception_handler
from fastapi.security import HTTPAuthorizationCredentials
from hypothesis import given
from hypothesis import strategies as st
from jwt import PyJWK
from jwt.algorithms import ECAlgorithm, RSAAlgorithm
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError
from starlette.requests import Request
from starlette.responses import Response

import server.shared.auth as auth
from server.config import Settings
from server.shared.auth import get_current_user_id, verify_jwt

ISSUER = "http://127.0.0.1:54321/auth/v1"
AUDIENCE = "authenticated"
SUBJECT = "d9428888-122b-11e1-b85c-61cd3cbb3210"


class FakeSigningKeyClient:
    """JWT 検証に使う公開鍵を返す偽 JWKS クライアント。"""

    def __init__(self, signing_key: PyJWK) -> None:
        self.signing_key = signing_key

    def get_signing_key_from_jwt(self, token: str) -> PyJWK:
        """トークンの kid に対応するテスト用公開鍵を返す。"""
        assert jwt.get_unverified_header(token)["kid"] == self.signing_key.key_id
        return self.signing_key


def _settings() -> Settings:
    """JWT 検証テストで使う Supabase 設定を作る。"""
    return Settings(
        database_url="postgresql://localhost/test",
        supabase_url="http://127.0.0.1:54321",
        supabase_jwks_url="http://127.0.0.1:54321/auth/v1/.well-known/jwks.json",
        _env_file=None,
    )


def _key_pair(
    algorithm: str,
) -> tuple[EllipticCurvePrivateKey | RSAPrivateKey, PyJWK]:
    """ES256 または RS256 の JWT 署名用秘密鍵と公開鍵を作る。"""
    if algorithm == "ES256":
        private_key = ec.generate_private_key(ec.SECP256R1())
        jwk_data = json.loads(ECAlgorithm.to_jwk(private_key.public_key()))
    else:
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk_data = json.loads(RSAAlgorithm.to_jwk(private_key.public_key()))

    jwk_data["kid"] = "test-key"
    jwk_data["alg"] = algorithm
    jwk_data["use"] = "sig"
    return private_key, PyJWK.from_dict(jwk_data)


def _token(
    algorithm: str,
    private_key: EllipticCurvePrivateKey | RSAPrivateKey | str,
    **claims: object,
) -> str:
    """指定された claim と鍵で署名済み JWT を作る。"""
    payload: dict[str, object] = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": int(time.time()) + 60,
        "sub": SUBJECT,
    }
    payload.update(claims)
    return jwt.encode(
        payload,
        private_key,
        algorithm=algorithm,
        headers={"kid": "test-key"},
    )


def _verifier(
    monkeypatch: pytest.MonkeyPatch,
    signing_key: PyJWK,
) -> Callable[[str], UUID]:
    """設定と JWKS クライアントをテスト用に差し替えた検証関数を作る。"""
    monkeypatch.setattr(auth, "get_settings", _settings)
    client = FakeSigningKeyClient(signing_key)
    return lambda token: verify_jwt(token, client)


@pytest.mark.parametrize("algorithm", ["ES256", "RS256"])
def test_verify_jwt_accepts_supported_signed_tokens(
    algorithm: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 許可した両方式で署名・各 claim が正しいJWTをユーザーIDへ変換する。
    private_key, signing_key = _key_pair(algorithm)
    verify = _verifier(monkeypatch, signing_key)

    assert verify(_token(algorithm, private_key)) == UUID(SUBJECT)


def test_verify_jwt_rejects_unsupported_algorithm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # HS256を許可せず、共有秘密鍵を使う方式への切り替え攻撃を防ぐ。
    _private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)
    token = _token("HS256", "attacker-controlled-secret-that-is-long-enough")

    with pytest.raises(HTTPException) as error:
        verify(token)

    assert error.value.status_code == 401


def test_verify_jwt_rejects_invalid_signature(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # claim が正しくても署名が改ざんされたトークンを拒否する。
    private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)
    token = _token("ES256", private_key)
    header, payload, _signature = token.split(".")
    tampered_token = f"{header}.{payload}.not-a-valid-signature"

    with pytest.raises(HTTPException) as error:
        verify(tampered_token)

    assert error.value.status_code == 401


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "https://wrong.example/auth/v1"),
        ("aud", "other-service"),
        ("exp", 1),
        ("sub", "not-a-uuid"),
    ],
)
def test_verify_jwt_rejects_invalid_claims(
    claim: str,
    value: object,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # issuer・audience・期限・UUID形式のユーザーIDが不正なJWTをすべて拒否する。
    private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)
    token = _token("ES256", private_key, **{claim: value})

    with pytest.raises(HTTPException) as error:
        verify(token)

    assert error.value.status_code == 401


@given(subject=st.uuids())
def test_verify_jwt_accepts_any_uuid_subject(
    subject: UUID,
) -> None:
    # 形式の異なるUUIDでも、正しい署名とclaimがあればユーザーIDとして読める。
    private_key, signing_key = _key_pair("ES256")
    client = FakeSigningKeyClient(signing_key)
    token = _token("ES256", private_key, sub=str(subject))

    with patch.object(auth, "get_settings", _settings):
        assert verify_jwt(token, client) == subject


@pytest.mark.parametrize("claim", ["iss", "aud", "exp", "sub"])
def test_verify_jwt_rejects_missing_required_claims(
    claim: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 必須 claim が欠けたJWTを有効なトークンとして受け入れない。
    private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)
    claims: dict[str, object] = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "exp": int(time.time()) + 60,
        "sub": SUBJECT,
    }
    del claims[claim]
    token = jwt.encode(
        claims,
        private_key,
        algorithm="ES256",
        headers={"kid": "test-key"},
    )

    with pytest.raises(HTTPException) as error:
        verify(token)

    assert error.value.status_code == 401


def test_verify_jwt_rejects_token_expiring_at_current_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 時計ずれ許容0秒のため、期限が現在時刻ちょうどのJWTも拒否する。
    private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)
    token = _token("ES256", private_key, exp=int(time.time()))

    with pytest.raises(HTTPException) as error:
        verify(token)

    assert error.value.status_code == 401


def test_verify_jwt_rejects_malformed_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # JWTの形式自体が壊れている入力を認証失敗として扱う。
    _private_key, signing_key = _key_pair("ES256")
    verify = _verifier(monkeypatch, signing_key)

    with pytest.raises(HTTPException) as error:
        verify("not-a-jwt")

    response = _error_response(error.value)

    assert response.status_code == 401
    body = bytes(response.body)
    assert json.loads(body) == {"detail": "Invalid authentication token"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_verify_jwt_returns_401_for_unknown_signing_key() -> None:
    # JWKSからJWTのkidに一致する鍵が見つからない場合は、無効なJWTとして401にする。
    class UnknownSigningKeyClient:
        def get_signing_key_from_jwt(self, token: str) -> PyJWK:
            assert token == "token-with-unknown-kid"
            raise PyJWKClientError("internal JWKS details")

    with pytest.raises(HTTPException) as error:
        auth.verify_jwt("token-with-unknown-kid", UnknownSigningKeyClient())

    response = _error_response(error.value)

    assert response.status_code == 401
    body = bytes(response.body)
    assert json.loads(body) == {"detail": "Invalid authentication token"}
    assert response.headers["www-authenticate"] == "Bearer"
    assert "internal JWKS details" not in body.decode("utf-8")


def test_get_signing_key_returns_generic_503_for_jwks_connection_failure() -> None:
    # JWKS通信に失敗した場合は503にし、内部の接続エラー詳細をクライアントへ漏らさない。
    class UnavailableSigningKeyClient:
        def get_signing_key_from_jwt(self, token: str) -> PyJWK:
            assert token == "token"
            raise PyJWKClientConnectionError("internal endpoint and secret details")

    with pytest.raises(HTTPException) as error:
        auth.get_signing_key("token", UnavailableSigningKeyClient())

    response = _error_response(error.value)

    assert response.status_code == 503
    body = bytes(response.body)
    assert json.loads(body) == {"detail": "Authentication keys unavailable"}
    assert "secret" not in body.decode("utf-8")


def _error_response(error: HTTPException) -> Response:
    """FastAPI標準のHTTP例外ハンドラーでエラー応答を作る。"""
    request = Request({"type": "http", "headers": []})
    return asyncio.run(http_exception_handler(request, error))


def _credentials(
    authorization: str | None,
) -> HTTPAuthorizationCredentials | None:
    """HTTP Bearer解析処理にAuthorizationヘッダーを渡す。"""
    headers = [] if authorization is None else [(b"authorization", authorization.encode("utf-8"))]
    request = Request({"type": "http", "headers": headers})
    return asyncio.run(auth._bearer_scheme(request))


def test_current_user_dependency_passes_verified_user_id_to_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Bearerトークンを検証関数に渡し、依存関数の戻り値としてユーザーIDを返す。
    user_id = UUID(SUBJECT)
    received_tokens: list[str] = []

    def fake_verify_jwt(token: str) -> UUID:
        received_tokens.append(token)
        return user_id

    monkeypatch.setattr(auth, "verify_jwt", fake_verify_jwt)
    credentials = _credentials("Bearer valid-token")

    assert get_current_user_id(credentials) == user_id
    assert received_tokens == ["valid-token"]


@pytest.mark.parametrize("authorization", [None, "Basic credentials", "Bearer"])
def test_current_user_dependency_rejects_missing_or_non_bearer_credentials(
    authorization: str | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Bearer認証情報がない・形式が違う場合はJWT検証前に401で拒否する。
    received_tokens: list[str] = []

    def fake_verify_jwt(token: str) -> UUID:
        received_tokens.append(token)
        return UUID(SUBJECT)

    monkeypatch.setattr(auth, "verify_jwt", fake_verify_jwt)
    credentials = _credentials(authorization)

    with pytest.raises(HTTPException) as error:
        get_current_user_id(credentials)

    assert error.value.status_code == 401
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}
    assert received_tokens == []


@pytest.mark.parametrize(
    ("status_code", "detail"),
    [
        (401, "Invalid authentication token"),
        (503, "Authentication keys unavailable"),
    ],
)
def test_current_user_dependency_propagates_jwt_verification_errors(
    status_code: int,
    detail: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # トークン不正の401とJWKS障害の503を認証依存関数が保ったまま返す。
    def failing_verify_jwt(_token: str) -> UUID:
        raise HTTPException(status_code=status_code, detail=detail)

    monkeypatch.setattr(auth, "verify_jwt", failing_verify_jwt)
    credentials = _credentials("Bearer token")

    with pytest.raises(HTTPException) as error:
        get_current_user_id(credentials)

    assert error.value.status_code == status_code
    assert error.value.detail == detail
