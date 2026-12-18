"""写真保存アダプタと HTTP による保存・署名の接続を確認する。"""

import json

import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.catalog.adapters.outbound.image_storage import ImageStorage

BASE_URL = "https://storage.example.test"


@pytest.fixture(scope="module")
def storage_client_class():
    from server.modules.catalog.adapters.outbound.storage_http_client import StorageHttpClient

    return StorageHttpClient


@pytest.mark.asyncio
@given(expires_in_seconds=st.integers(min_value=1, max_value=3600))
async def test_save_photo_uploads_then_signs_the_same_object(
    storage_client_class, expires_in_seconds
):
    # 設定済みの HTTP クライアントで保存し、同じキーに指定の有効期限で署名する。
    requests: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(200)
        signed_path = request.url.path.removeprefix("/storage/v1")
        return httpx.Response(200, json={"signedURL": f"{signed_path}?token=example"})

    async with httpx.AsyncClient(
        base_url=BASE_URL,
        headers={"apikey": "test-key"},
        transport=httpx.MockTransport(respond),
    ) as http:
        storage = ImageStorage(
            client=storage_client_class(http=http, expires_in_seconds=expires_in_seconds)
        )
        result = await storage.save_photo(b"photo", user_id="user-1")

    upload_request, sign_request = requests
    object_path = upload_request.url.path.removeprefix("/storage/v1/object/")
    assert upload_request.url.path.startswith("/storage/v1/object/tea-images/user-1/")
    assert upload_request.content == b"photo"
    assert sign_request.url.path == f"/storage/v1/object/sign/{object_path}"
    assert json.loads(sign_request.content) == {"expiresIn": expires_in_seconds}
    assert all(request.headers["apikey"] == "test-key" for request in requests)
    assert result == f"{BASE_URL}{sign_request.url.path}?token=example"


async def test_save_photo_stops_when_http_upload_fails(storage_client_class):
    # 保存リクエストが失敗した場合は署名リクエストを送らない。
    paths: list[str] = []

    def respond(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(403)

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        storage = ImageStorage(client=storage_client_class(http=http, expires_in_seconds=300))

        with pytest.raises(httpx.HTTPStatusError) as raised:
            await storage.save_photo(b"photo", user_id="user-1")

    assert raised.value.response.status_code == 403
    (upload_path,) = paths
    assert upload_path.startswith("/storage/v1/object/tea-images/user-1/")
