"""ローカル Supabase Storage で写真の保存と署名付き URL を確認する。"""

import io
import json
import os
import subprocess
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from PIL import Image

pytestmark = pytest.mark.integration


@pytest.fixture
def local_storage_credentials() -> tuple[httpx.URL, str]:
    url = os.environ.get("SUPABASE_URL", "http://127.0.0.1:54321")
    service_role_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not service_role_key:
        try:
            status = subprocess.run(
                ["pnpm", "exec", "supabase", "--workdir", "packages", "status", "-o", "json"],
                cwd=Path(__file__).resolve().parents[5],
                capture_output=True,
                check=True,
                timeout=15,
            )
            local = json.loads(status.stdout)
            url = local["API_URL"]
            service_role_key = local["SERVICE_ROLE_KEY"]
        except OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError:
            pytest.fail("Could not read local Supabase credentials. Check Supabase and Docker.")

    base_url = httpx.URL(url)
    if base_url.host not in {"127.0.0.1", "localhost", "::1"}:
        pytest.fail("SUPABASE_URL must point to a local Supabase instance")
    if not isinstance(service_role_key, str) or not service_role_key:
        pytest.fail("Local Supabase did not provide a service role key")
    return base_url, service_role_key


async def test_registration_photo_saver_returns_a_downloadable_signed_url(
    local_storage_credentials: tuple[httpx.URL, str],
):
    # 実際に写真を保存し、署名付き URL だけで同じバイト列を取得できる。
    from server.main import build_registration_photo_saver

    base_url, service_role_key = local_storage_credentials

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
