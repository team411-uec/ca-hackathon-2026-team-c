"""撮影画像の保存と、保存先の署名付き URL の発行を確認する。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from hypothesis import given
from hypothesis import strategies as st
from server.modules.catalog.adapters.outbound.supabase_image_storage import (
    SupabaseImageStorage,
)

SIGNED_URL = "https://storage.example.test/object/sign/tea-images/photo?token=signed"


@pytest.mark.asyncio
@given(photo=st.binary(min_size=1, max_size=256))
async def test_returns_signed_url_for_uploaded_photo(photo):
    # 写真をそのまま保存し、同じバケットとオブジェクトキーで発行した URL を返す。
    client = SimpleNamespace(
        upload=AsyncMock(), create_signed_url=AsyncMock(return_value=SIGNED_URL)
    )
    storage = SupabaseImageStorage(client=client)

    result = await storage.save_photo(photo, user_id="user-1")

    assert result == SIGNED_URL
    client.upload.assert_awaited_once()
    object_key = client.upload.await_args.kwargs["object_key"]
    assert object_key.startswith("user-1/")
    client.upload.assert_awaited_once_with(bucket="tea-images", object_key=object_key, data=photo)
    client.create_signed_url.assert_awaited_once_with(bucket="tea-images", object_key=object_key)


async def test_does_not_sign_when_upload_fails():
    # 保存に失敗した写真の URL は発行せず、保存エラーを呼び出し元に返す。
    error = OSError("upload failed")
    client = SimpleNamespace(upload=AsyncMock(side_effect=error), create_signed_url=AsyncMock())
    storage = SupabaseImageStorage(client=client)

    with pytest.raises(OSError, match="upload failed") as raised:
        await storage.save_photo(b"package-photo", user_id="user-1")

    assert raised.value is error
    client.upload.assert_awaited_once()
    client.create_signed_url.assert_not_awaited()
