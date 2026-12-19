"""写真保存の HTTP クライアントの接続設定と終了を確認する。"""

import json

import httpx
import pytest
from pydantic import SecretStr

BASE_URL = "https://storage.example.test"
SERVICE_ROLE_KEY = "test-service-role-key"
PHOTO = b"photo"


@pytest.mark.parametrize("upload_status", [200, 403], ids=["success", "upload-rejected"])
async def test_photo_saver_configures_and_closes_storage_http_client(monkeypatch, upload_status):
    # Storage に認証情報を渡し、成功時も HTTP エラー時もクライアントを閉じる。
    from server.main import open_registration_photo_saver

    requests: list[httpx.Request] = []
    clients: list[httpx.AsyncClient] = []
    original_send = httpx.AsyncClient.send

    async def send(_transport: httpx.AsyncHTTPTransport, request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(upload_status)
        signed_path = request.url.path.removeprefix("/storage/v1")
        return httpx.Response(200, json={"signedURL": f"{signed_path}?token=example"})

    async def record_client(client: httpx.AsyncClient, request: httpx.Request, **kwargs):
        clients.append(client)
        return await original_send(client, request, **kwargs)

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", send)
    monkeypatch.setattr(httpx.AsyncClient, "send", record_client)
    context = open_registration_photo_saver(
        supabase_url=BASE_URL,
        service_role_key=SecretStr(SERVICE_ROLE_KEY),
        expires_in_seconds=180,
    )

    if upload_status == 200:
        async with context as save_photo:
            signed_url = await save_photo(PHOTO, user_id="user-1")
            assert not clients[0].is_closed
        upload, sign = requests
        assert upload.url.path.startswith("/storage/v1/object/tea-images/user-1/")
        assert upload.content == PHOTO
        assert json.loads(sign.content) == {"expiresIn": 180}
        assert signed_url == f"{BASE_URL}{sign.url.path}?token=example"
    else:
        with pytest.raises(httpx.HTTPStatusError) as raised:
            async with context as save_photo:
                await save_photo(PHOTO, user_id="user-1")
        assert raised.value.response.status_code == 403
        assert len(requests) == 1

    assert all(request.url.host == "storage.example.test" for request in requests)
    assert all(request.headers["apikey"] == SERVICE_ROLE_KEY for request in requests)
    assert all(
        request.headers["Authorization"] == f"Bearer {SERVICE_ROLE_KEY}" for request in requests
    )
    assert all(client is clients[0] for client in clients)
    assert clients[0].is_closed
