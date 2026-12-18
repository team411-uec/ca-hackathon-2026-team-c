"""設定済みの HTTP クライアントで画像の保存と署名を行う。"""

from typing import TYPE_CHECKING

from server.modules.catalog.adapters.outbound import storage_http

if TYPE_CHECKING:
    from httpx import AsyncClient


class StorageHttpClient:
    """画像保存アダプタが使う HTTP クライアント。"""

    def __init__(self, *, http: AsyncClient, expires_in_seconds: int) -> None:
        """設定済みの HTTP クライアントと署名 URL の有効期間を受け取る。

        Parameters
        ----------
        http : AsyncClient
            接続先と認証が設定済みの HTTP クライアント。
        expires_in_seconds : int
            署名付き URL の有効期間（秒）。
        """
        self._http = http
        self._expires_in_seconds = expires_in_seconds

    async def upload(self, *, bucket: str, object_key: str, data: bytes) -> None:
        """画像データを指定のバケットとキーに保存する。"""
        await storage_http.upload(http=self._http, bucket=bucket, object_key=object_key, data=data)

    async def create_signed_url(self, *, bucket: str, object_key: str) -> str:
        """指定の画像への署名付き URL を設定済みの有効期間で発行する。"""
        return await storage_http.create_signed_url(
            http=self._http,
            bucket=bucket,
            object_key=object_key,
            expires_in_seconds=self._expires_in_seconds,
        )
