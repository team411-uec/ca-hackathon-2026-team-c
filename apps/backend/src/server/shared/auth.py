"""Supabase JWKS を使った JWT 認証の共通処理。"""

import json
import logging
from functools import lru_cache
from typing import Annotated, Protocol, cast
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWK, PyJWKClient
from jwt.api_jwk import PyJWKSet
from jwt.exceptions import PyJWKClientConnectionError, PyJWKClientError, PyJWKSetError, PyJWTError

from server.config import Settings, get_settings

logger = logging.getLogger(__name__)
_bearer_scheme = HTTPBearer(auto_error=False)


class SigningKeyClient(Protocol):
    """JWT ヘッダーの kid に対応する署名鍵を取得するクライアント。"""

    def get_signing_key_from_jwt(self, token: str) -> PyJWK | None: ...


class SupabaseJWKClient(PyJWKClient):
    """JWKS応答の形式不備を、鍵が見つからない場合と区別するクライアント。"""

    @staticmethod
    def _as_jwk_set_payload(data: object) -> dict[str, object]:
        """JWKSのトップレベルがJSONオブジェクトであることを確かめる。"""
        if not isinstance(data, dict):
            raise PyJWKSetError("The JWKS endpoint did not return a JSON object")
        return cast(dict[str, object], data)

    def fetch_data(self) -> object:
        """JSONとして読めないJWKS応答を、503にできるJWKS形式エラーへ変換する。"""
        try:
            return super().fetch_data()
        except json.JSONDecodeError as error:
            raise PyJWKSetError("The JWKS endpoint returned invalid JSON") from error

    @staticmethod
    def _get_signing_keys_from_jwk_set(jwk_set: PyJWKSet) -> list[PyJWK]:
        """署名用の鍵がないJWKSを、トークンのkid不一致と区別する。"""
        try:
            return PyJWKClient._get_signing_keys_from_jwk_set(jwk_set)
        except PyJWKClientError as error:
            raise PyJWKSetError("The JWKS endpoint did not contain usable signing keys") from error


def _unauthorized() -> HTTPException:
    """JWT が無効な場合に返す共通の401エラーを作る。"""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_jwks_client(settings: Settings) -> PyJWKClient:
    """設定に基づいて、キャッシュ付きの Supabase JWKS クライアントを作る。

    Parameters
    ----------
    settings : Settings
        Supabase の JWKS URL などを含む設定。

    Returns
    -------
    PyJWKClient
        5分間キャッシュし、5秒でタイムアウトするクライアント。
    """
    return SupabaseJWKClient(
        str(settings.supabase_jwks_url),
        cache_jwk_set=True,
        lifespan=300,
        timeout=5,
        cooldown_duration=30,
    )


@lru_cache(maxsize=1)
def get_jwks_client() -> PyJWKClient:
    """プロセス内で共有する JWKS クライアントを返す。

    Returns
    -------
    PyJWKClient
        キャッシュを共有する JWKS クライアント。
    """
    return create_jwks_client(get_settings())


def get_signing_key(
    token: str,
    jwks_client: SigningKeyClient | None = None,
) -> PyJWK:
    """JWKS から JWT に対応する署名鍵を取得する。

    Parameters
    ----------
    token : str
        署名鍵の `kid` を含む JWT。
    jwks_client : SigningKeyClient | None
        署名鍵を取得するクライアント。省略時はプロセス内で共有するクライアントを使う。

    Returns
    -------
    PyJWK
        JWT の署名検証に使う公開鍵。

    Raises
    ------
    HTTPException
        JWKS を取得できない、使える鍵がない、または鍵が返らない場合に503。
    """
    client = get_jwks_client() if jwks_client is None else jwks_client
    try:
        signing_key = client.get_signing_key_from_jwt(token)
    except PyJWKClientConnectionError as error:
        logger.warning(
            "Supabase JWKSの取得に失敗しました (%s): %s",
            type(error).__name__,
            error,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication keys unavailable",
        ) from None
    except PyJWKSetError as error:
        logger.warning(
            "Supabase JWKSに利用可能な鍵がありません (%s): %s",
            type(error).__name__,
            error,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication keys unavailable",
        ) from None

    if signing_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication keys unavailable",
        )

    return signing_key


def verify_jwt(
    token: str,
    jwks_client: SigningKeyClient | None = None,
) -> UUID:
    """JWT の署名と必須 claim を検証し、UUID形式のユーザーIDを返す。

    Parameters
    ----------
    token : str
        検証する Supabase のアクセストークン。
    jwks_client : SigningKeyClient | None
        署名鍵を取得するクライアント。省略時はプロセス内の共有クライアントを使う。

    Returns
    -------
    UUID
        JWT の `sub` に含まれるユーザーID。

    Raises
    ------
    HTTPException
        署名・claim・ユーザーIDが無効な場合は401。JWKSを取得できない場合は503。
    """
    try:
        signing_key = get_signing_key(token, jwks_client)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            issuer=get_settings().supabase_issuer,
            audience="authenticated",
            leeway=0,
            options={"require": ["iss", "aud", "exp", "sub"]},
        )
    except PyJWKClientError:
        raise _unauthorized() from None
    except PyJWTError:
        raise _unauthorized() from None

    try:
        return UUID(claims["sub"])
    except AttributeError, TypeError, ValueError:
        raise _unauthorized() from None


def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> UUID:
    """Bearerトークンを検証し、認証済みユーザーのUUIDをAPIへ渡す。

    Parameters
    ----------
    credentials : HTTPAuthorizationCredentials | None
        FastAPIがAuthorizationヘッダーから読み取ったBearer認証情報。

    Returns
    -------
    UUID
        検証済みJWTの `sub` に含まれるユーザーID。

    Raises
    ------
    HTTPException
        認証情報がない場合は401。JWT検証の401または503もそのまま呼び出し元へ返す。
    """
    if credentials is None:
        raise _unauthorized()

    return verify_jwt(credentials.credentials)
