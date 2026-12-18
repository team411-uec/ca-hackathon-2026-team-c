"""オブジェクトストレージの HTTP 操作。"""

from typing import TYPE_CHECKING
from urllib.parse import quote, urljoin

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


async def create_signed_url(
    *, http: AsyncClient, bucket: str, object_key: str, expires_in_seconds: int
) -> str:
    """保存した写真を参照するための署名付き URL を発行する。

    Parameters
    ----------
    http : AsyncClient
        接続先と認証が設定済みの HTTP クライアント。
    bucket : str
        写真を保存したバケット名。
    object_key : str
        バケット内での写真のキー。
    expires_in_seconds : int
        署名付き URL の有効期間（秒）。

    Returns
    -------
    str
        写真を参照するための署名付き絶対 URL。

    Raises
    ------
    httpx.HTTPStatusError
        Storage が成功以外の HTTP ステータスを返した場合。
    ValueError
        応答から署名付きパスを取得できなかった場合。
    """
    bucket_path = quote(bucket, safe="")
    object_path = quote(object_key, safe="/")
    response = await http.post(
        f"/storage/v1/object/sign/{bucket_path}/{object_path}",
        json={"expiresIn": expires_in_seconds},
    )
    response.raise_for_status()

    payload = response.json()
    signed_path = payload.get("signedURL") if isinstance(payload, dict) else None
    if not isinstance(signed_path, str) or not signed_path.startswith("/object/sign/"):
        raise ValueError("Storage response must contain a valid signedURL")

    return urljoin(str(http.base_url), f"/storage/v1{signed_path}")
