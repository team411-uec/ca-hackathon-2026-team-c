"""Storage への写真アップロードの HTTP 契約を確認する。"""

import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st
from server.modules.catalog.adapters.outbound.storage_http import upload

BASE_URL = "https://storage.example.test"
BUCKET = "tea-images"
OBJECT_KEY = "user-1/photo.jpg"


@pytest.mark.asyncio
@given(data=st.binary(min_size=1, max_size=256))
async def test_upload_sends_photo_bytes_to_requested_object(data):
    # 指定されたバケットとキーに、受け取った写真のバイト列をそのまま送る。
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == f"/storage/v1/object/{BUCKET}/{OBJECT_KEY}"
        assert request.content == data
        return httpx.Response(200)

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        assert await upload(http=http, bucket=BUCKET, object_key=OBJECT_KEY, data=data) is None


async def test_upload_propagates_storage_http_error():
    # 保存を拒否されたら、Storage の HTTP エラーを呼び出し元に返す。
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "Permission denied"})

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(httpx.HTTPStatusError) as raised:
            await upload(http=http, bucket=BUCKET, object_key=OBJECT_KEY, data=b"photo")

    assert raised.value.response.status_code == 403
