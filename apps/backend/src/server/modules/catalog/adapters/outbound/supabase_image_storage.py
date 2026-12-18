"""Supabase Storage に茶葉の写真を保存するアダプタ。"""

from typing import Protocol, runtime_checkable
from uuid import uuid4


@runtime_checkable
class StorageClient(Protocol):
    """写真の保存と署名付き URL の発行に使うクライアント。"""

    async def upload(self, *, bucket: str, object_key: str, data: bytes) -> None: ...

    async def create_signed_url(self, *, bucket: str, object_key: str) -> str: ...


class SupabaseImageStorage:
    """非公開の茶葉画像バケットに保存し、写真の参照先を返す。"""

    def __init__(self, *, client: object) -> None:
        if not isinstance(client, StorageClient):
            raise TypeError("Storage client must provide upload and create_signed_url")
        self._client = client

    async def save_photo(self, photo: bytes, *, user_id: str) -> str:
        """写真を保存し、保存したオブジェクトの署名付き URL を返す。

        Parameters
        ----------
        photo : bytes
            撮影した画像データ。
        user_id : str
            写真を登録する認証済み利用者の ID。

        Returns
        -------
        str
            保存した写真の署名付き URL。
        """
        bucket = "tea-images"
        object_key = f"{user_id}/{uuid4()}"
        await self._client.upload(bucket=bucket, object_key=object_key, data=photo)
        return await self._client.create_signed_url(bucket=bucket, object_key=object_key)
