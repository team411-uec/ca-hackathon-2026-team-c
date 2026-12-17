"""catalog: 写真から類似の茶葉を探す一連の流れ（issue #25 の完了条件）。

実際の SigLIP 2 による埋め込みと、実際の DB（pgvector）への問い合わせを通して、
「写真を入れると類似の茶葉が上位数件返る」ことを確認する。
"""

import io
import uuid
from collections.abc import AsyncIterator

import pytest
from pgvector import Vector
from pgvector.psycopg import register_vector_async
from PIL import Image
from psycopg import AsyncConnection

from server.modules.catalog.adapters.outbound.pg_similar_tea_finder import PgSimilarTeaFinder
from server.modules.catalog.adapters.outbound.siglip_image_embedder import SiglipImageEmbedder
from server.modules.catalog.adapters.outbound.siglip_onnx_infer import load_siglip_vision_infer
from server.modules.catalog.application.find_similar_teas_by_photo import (
    find_similar_teas_by_photo,
)

pytestmark = [pytest.mark.integration, pytest.mark.model]


def _photo_bytes(color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (32, 32), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    await register_vector_async(conn)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


async def test_finds_the_tea_whose_registered_photo_matches(connection: AsyncConnection) -> None:
    embedder = SiglipImageEmbedder(infer=load_siglip_vision_infer())
    user_id = uuid.uuid4()
    tea_a = uuid.uuid4()
    tea_b = uuid.uuid4()
    photo_a = _photo_bytes((220, 30, 30))
    photo_b = _photo_bytes((30, 30, 220))

    await connection.execute("insert into auth.users (id) values (%s)", (user_id,))
    await connection.execute("insert into users (id) values (%s)", (user_id,))
    await connection.execute(
        "insert into teas (id, name, form) values (%s, 'tea-a', 'leaf')", (tea_a,)
    )
    await connection.execute(
        "insert into teas (id, name, form) values (%s, 'tea-b', 'leaf')", (tea_b,)
    )
    for tea_id, photo in ((tea_a, photo_a), (tea_b, photo_b)):
        embedding = await embedder.embed(photo)
        # storage_path は一意制約があるため、茶葉ごとに異なる値にする
        await connection.execute(
            "insert into tea_images (tea_id, uploaded_by, kind, storage_path, embedding)"
            " values (%(tea_id)s, %(user_id)s, 'sachet', %(storage_path)s, %(embedding)s)",
            {
                "tea_id": tea_id,
                "user_id": user_id,
                "storage_path": f"dummy/{tea_id}",
                "embedding": Vector(embedding),
            },
        )

    finder = PgSimilarTeaFinder(connection)

    result = await find_similar_teas_by_photo(photo_a, embedder=embedder, finder=finder)

    assert result
    assert result[0].tea_id == str(tea_a)
