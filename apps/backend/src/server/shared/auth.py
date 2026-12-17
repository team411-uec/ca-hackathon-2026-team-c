"""Supabase JWKS を使った JWT 認証の共通処理。"""

from functools import lru_cache
from typing import Protocol

from fastapi import HTTPException, status
from jwt import PyJWK, PyJWKClient
from jwt.exceptions import PyJWKClientConnectionError, PyJWKSetError

from server.config import Settings, get_settings


class SigningKeyClient(Protocol):
    """JWT ヘッダーの kid に対応する署名鍵を取得するクライアント。"""

    def get_signing_key_from_jwt(self, token: str) -> PyJWK | None: ...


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
    return PyJWKClient(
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


def get_signing_key(token: str, jwks_client: SigningKeyClient) -> PyJWK:
    """JWKS から JWT に対応する署名鍵を取得する。

    Parameters
    ----------
    token : str
        署名鍵の `kid` を含む JWT。
    jwks_client : SigningKeyClient
        署名鍵を取得するクライアント。

    Returns
    -------
    PyJWK
        JWT の署名検証に使う公開鍵。

    Raises
    ------
    HTTPException
        JWKS を取得できない、使える鍵がない、または鍵が返らない場合に503。
    """
    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
    except PyJWKClientConnectionError, PyJWKSetError:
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
