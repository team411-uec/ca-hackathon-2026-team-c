"""オブジェクトストレージの HTTP 操作。"""

from typing import TYPE_CHECKING
from urllib.parse import quote

if TYPE_CHECKING:
    from httpx import AsyncClient


async def upload(*, http: AsyncClient, bucket: str, object_key: str, data: bytes) -> None:
    """指定されたバケットとキーに写真をアップロードする。

    Parameters
    ----------
    http : AsyncClient
        接続先と認証が設定済みの HTTP クライアント。
    bucket : str
        保存先のバケット名。
    object_key : str
        バケット内でのオブジェクトキー。
    data : bytes
        保存する写真データ。

    Raises
    ------
    httpx.HTTPStatusError
        Storage が成功以外の HTTP ステータスを返した場合。
    """
    bucket_path = quote(bucket, safe="")
    object_path = quote(object_key, safe="/")
    response = await http.post(
        f"/storage/v1/object/{bucket_path}/{object_path}",
        content=data,
        headers={"Content-Type": "application/octet-stream"},
    )
    response.raise_for_status()
