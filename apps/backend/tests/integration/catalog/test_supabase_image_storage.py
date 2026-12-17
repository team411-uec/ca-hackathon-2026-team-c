"""catalog: SupabaseImageStorage（出口アダプタ、issue #72）。

実際のローカル Supabase Storage に対して保存・署名付きURL発行を確認する。
"""

import pytest
from server.modules.catalog.adapters.outbound.supabase_image_storage import (
    SupabaseImageStorage,
)

from server.modules.catalog.ports import ImageStorageError

pytestmark = pytest.mark.integration


@pytest.fixture
def storage(storage_settings: tuple[str, str]) -> SupabaseImageStorage:
    base_url, service_role_key = storage_settings
    return SupabaseImageStorage(
        base_url=base_url, service_role_key=service_role_key, bucket="tea-images"
    )


# 写真を保存すると、一意なパスが返る
async def test_save_returns_a_path(storage: SupabaseImageStorage) -> None:
    path = await storage.save(b"photo-bytes", content_type="image/png")

    assert path


# 同じ写真を2回保存しても、別のパスになる（上書き・衝突しない）
async def test_save_returns_different_paths_for_each_call(
    storage: SupabaseImageStorage,
) -> None:
    first = await storage.save(b"photo-bytes", content_type="image/png")
    second = await storage.save(b"photo-bytes", content_type="image/png")

    assert first != second


# 保存した写真の署名付きURLを取得できる
async def test_create_signed_url_returns_a_url(storage: SupabaseImageStorage) -> None:
    path = await storage.save(b"photo-bytes", content_type="image/png")

    signed_url = await storage.create_signed_url(path)

    assert signed_url.startswith("http")


# 存在しないバケットを操作すると、技術的な失敗として ImageStorageError を送出する
async def test_save_raises_image_storage_error_for_unknown_bucket(
    storage_settings: tuple[str, str],
) -> None:
    base_url, service_role_key = storage_settings
    storage = SupabaseImageStorage(
        base_url=base_url, service_role_key=service_role_key, bucket="no-such-bucket"
    )

    with pytest.raises(ImageStorageError):
        await storage.save(b"photo-bytes", content_type="image/png")
