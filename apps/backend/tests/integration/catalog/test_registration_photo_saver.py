"""ローカル Supabase Storage で写真の保存と署名付き URL を確認する。"""

import io
import os
from uuid import uuid4

import httpx
import pytest
from PIL import Image

pytestmark = pytest.mark.integration


async def test_registration_photo_saver_returns_a_downloadable_signed_url():
    # 実際に写真を保存し、署名付き URL だけで同じバイト列を取得できる。
    from server.main import build_registration_photo_saver

    base_url = httpx.URL(os.environ.get("SUPABASE_URL", "http://127.0.0.1:54321"))
    if base_url.host not in {"127.0.0.1", "localhost", "::1"}:
        pytest.fail("SUPABASE_URL must point to a local Supabase instance")
    service_role_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not service_role_key:
        pytest.fail("Set SUPABASE_SERVICE_ROLE_KEY for the local Supabase instance")

    with io.BytesIO() as buffer:
        Image.new("RGB", (16, 16), "brown").save(buffer, format="PNG")
        photo = buffer.getvalue()

    user_id = str(uuid4())
    uploaded_keys: list[str] = []
    object_prefix = "/storage/v1/object/tea-images/"

    async def record_upload(response: httpx.Response) -> None:
        path = response.request.url.path
        if response.is_success and path.startswith(f"{object_prefix}{user_id}/"):
            uploaded_keys.append(path.removeprefix(object_prefix))

    async with httpx.AsyncClient(
        base_url=base_url,
        headers={"apikey": service_role_key, "Authorization": f"Bearer {service_role_key}"},
        event_hooks={"response": [record_upload]},
    ) as storage_http:
        save_photo = build_registration_photo_saver(http=storage_http, expires_in_seconds=300)

        try:
            signed_url = await save_photo(photo, user_id=user_id)
            assert httpx.URL(signed_url).host == base_url.host
            async with httpx.AsyncClient() as anonymous_http:
                downloaded = await anonymous_http.get(signed_url)
            downloaded.raise_for_status()
            assert downloaded.content == photo
        finally:
            if uploaded_keys:
                deleted = await storage_http.request(
                    "DELETE", "/storage/v1/object/tea-images", json={"prefixes": uploaded_keys}
                )
                deleted.raise_for_status()
