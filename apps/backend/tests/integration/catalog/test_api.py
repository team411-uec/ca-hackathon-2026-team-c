"""catalog: 他モジュールに公開する関数（issue #72）。"""

import uuid
from collections.abc import AsyncIterator

import pytest
from psycopg import AsyncConnection

from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
from server.modules.catalog.adapters.outbound.supabase_image_storage import (
    SupabaseImageStorage,
)
from server.modules.catalog.api import find_tea_by_jan, save_registration_photo

pytestmark = pytest.mark.integration


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


# find_tea_by_jan は、JAN が一致する共有の茶葉を返す
async def test_find_tea_by_jan_returns_matching_tea(connection: AsyncConnection) -> None:
    tea_id = uuid.uuid4()
    await connection.execute(
        "insert into teas (id, name, jan_code, form) values (%s, 't', '4901234567894', 'leaf')",
        (tea_id,),
    )

    result = await find_tea_by_jan("4901234567894", PgTeaRepository(connection))

    assert result is not None
    assert result.id == tea_id


# save_registration_photo は、写真を保存して署名付きURLを返す
async def test_save_registration_photo_returns_a_signed_url(
    storage_settings: tuple[str, str],
) -> None:
    base_url, service_role_key = storage_settings
    image_storage = SupabaseImageStorage(
        base_url=base_url, service_role_key=service_role_key, bucket="tea-images"
    )

    signed_url = await save_registration_photo(
        b"photo-bytes", content_type="image/png", image_storage=image_storage
    )

    assert signed_url.startswith("http")
