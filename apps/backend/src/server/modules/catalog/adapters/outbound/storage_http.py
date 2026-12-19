"""オブジェクトストレージの HTTP 操作。"""

from typing import TYPE_CHECKING
from urllib.parse import quote, urljoin

if TYPE_CHECKING:
    from httpx import AsyncClient


def _image_content_type(data: bytes) -> str:
    """非公開バケットが受け付ける画像形式をヘッダーから判別する。"""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp":
        box_size = int.from_bytes(data[:4], "big")
        brands = (
            data[offset : offset + 4] for offset in range(16, min(box_size, len(data)) - 3, 4)
        )
        heic_brands = {b"heic", b"heix", b"hevc", b"hevx"}
        if data[8:12] in heic_brands or any(brand in heic_brands for brand in brands):
            return "image/heic"
    return "application/octet-stream"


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
        headers={"Content-Type": _image_content_type(data)},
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
