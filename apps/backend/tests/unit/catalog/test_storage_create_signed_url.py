"""Storage の署名付き URL 発行の HTTP 契約を確認する。"""

import json

import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.catalog.adapters.outbound.storage_http import create_signed_url

BASE_URL = "https://storage.example.test"
BUCKET = "tea-images"
OBJECT_KEY = "user-1/photo.jpg"


@pytest.mark.asyncio
@given(expires_in_seconds=st.integers(min_value=1, max_value=3600))
async def test_create_signed_url_sends_expiry_and_returns_absolute_url(expires_in_seconds):
    # 指定の有効期限を送り、Storage が返したパスを絶対 URL に変換する。
    signed_path = f"/object/sign/{BUCKET}/{OBJECT_KEY}?token=example"

    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == f"/storage/v1/object/sign/{BUCKET}/{OBJECT_KEY}"
        assert json.loads(request.content) == {"expiresIn": expires_in_seconds}
        return httpx.Response(200, json={"signedURL": signed_path})

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        result = await create_signed_url(
            http=http, bucket=BUCKET, object_key=OBJECT_KEY, expires_in_seconds=expires_in_seconds
        )

    assert result == f"{BASE_URL}/storage/v1{signed_path}"


async def test_create_signed_url_propagates_storage_http_error():
    # Storage が署名を拒否した場合、HTTP エラーを呼び出し元に返す。
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "Permission denied"})

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(httpx.HTTPStatusError) as raised:
            await create_signed_url(
                http=http, bucket=BUCKET, object_key=OBJECT_KEY, expires_in_seconds=300
            )

    assert raised.value.response.status_code == 403


async def test_create_signed_url_rejects_missing_url_in_success_response():
    # 成功応答に署名付き URL がなければ、応答の異常を呼び出し元に返す。
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={})

    async with httpx.AsyncClient(base_url=BASE_URL, transport=httpx.MockTransport(respond)) as http:
        with pytest.raises(ValueError, match="signedURL"):
            await create_signed_url(
                http=http, bucket=BUCKET, object_key=OBJECT_KEY, expires_in_seconds=300
            )
