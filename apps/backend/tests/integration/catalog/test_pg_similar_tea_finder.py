"""catalog: SimilarTeaFinder の pgvector 実装（issue #25）。

tea_images.embedding（vector(768)）に対する類似検索を、実際の DB で検証する。
"""

import uuid
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, Mock

import pytest
from pgvector import Vector
from pgvector.psycopg import register_vector_async
from psycopg import AsyncConnection

from server.modules.catalog.adapters.outbound.pg_similar_tea_finder import (
    PgSimilarTeaFinder,
)

pytestmark = pytest.mark.integration


def _vector(dominant_index: int) -> list[float]:
    """1 か所だけ 1.0 で、残りが 0.0 の 768 次元ベクトル。"""
    vector = [0.0] * 768
    vector[dominant_index] = 1.0
    return vector


async def _make_tea_image(
    connection: AsyncConnection, *, user_id: uuid.UUID, tea_id: uuid.UUID, embedding: list[float]
) -> None:
    # storage_path は一意制約があるため、呼び出すたびに異なる値にする
    storage_path = f"dummy/{uuid.uuid4()}"
    await connection.execute(
        "insert into tea_images (tea_id, uploaded_by, kind, storage_path, embedding)"
        " values (%(tea_id)s, %(user_id)s, 'sachet', %(storage_path)s, %(embedding)s)",
        {
            "tea_id": tea_id,
            "user_id": user_id,
            "storage_path": storage_path,
            "embedding": Vector(embedding),
        },
    )


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    await register_vector_async(conn)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


@pytest.fixture
async def fixtures(connection: AsyncConnection) -> dict[str, uuid.UUID]:
    user_id = uuid.uuid4()
    tea_a = uuid.uuid4()
    tea_b = uuid.uuid4()
    await connection.execute("insert into auth.users (id) values (%s)", (user_id,))
    await connection.execute("insert into users (id) values (%s)", (user_id,))
    await connection.execute(
        "insert into teas (id, name, form) values (%s, 'tea-a', 'leaf')", (tea_a,)
    )
    await connection.execute(
        "insert into teas (id, name, form) values (%s, 'tea-b', 'leaf')", (tea_b,)
    )
    await _make_tea_image(connection, user_id=user_id, tea_id=tea_a, embedding=_vector(0))
    await _make_tea_image(connection, user_id=user_id, tea_id=tea_b, embedding=_vector(1))
    return {"user_id": user_id, "tea_a": tea_a, "tea_b": tea_b}


async def test_returns_the_closest_tea_first(
    connection: AsyncConnection, fixtures: dict[str, uuid.UUID]
) -> None:
    finder = PgSimilarTeaFinder(connection)

    result = await finder.find_similar(_vector(0), limit=5)

    assert result[0].tea_id == str(fixtures["tea_a"])


async def test_respects_the_limit(
    connection: AsyncConnection, fixtures: dict[str, uuid.UUID]
) -> None:
    finder = PgSimilarTeaFinder(connection)

    result = await finder.find_similar(_vector(0), limit=1)

    assert len(result) == 1


async def test_returns_empty_list_when_no_tea_images_exist(connection: AsyncConnection) -> None:
    finder = PgSimilarTeaFinder(connection)

    result = await finder.find_similar(_vector(0), limit=5)

    assert result == []


async def test_registration_photo_search_respects_visibility_and_limit(connection, fixtures):
    # 登録時の画像検索では、最も近い非公開茶葉を除外してから上位候補を選ぶ。
    from server.main import build_registration_photo_search

    requester = fixtures["user_id"]
    shared_tea = fixtures["tea_a"]
    own_tea = fixtures["tea_b"]
    other_user_id, private_tea = uuid.uuid4(), uuid.uuid4()
    await connection.execute("insert into auth.users (id) values (%s)", (other_user_id,))
    await connection.execute("insert into users (id) values (%s)", (other_user_id,))
    await connection.execute(
        "update teas set owner_user_id = %s where id = %s", (requester, own_tea)
    )
    await connection.execute(
        "insert into teas (id, name, form, owner_user_id) values (%s, 'private', 'leaf', %s)",
        (private_tea, other_user_id),
    )
    embedding = _vector(2)
    embedding[0] = 0.5
    embedding[1] = 0.25
    await _make_tea_image(
        connection, user_id=other_user_id, tea_id=private_tea, embedding=embedding
    )
    embedder = Mock(embed=AsyncMock(return_value=embedding))
    search = build_registration_photo_search(connection, user_id=str(requester), embedder=embedder)

    result = await search(b"package-photo", limit=2)

    assert [tea.tea_id for tea in result] == [str(shared_tea), str(own_tea)]
    embedder.embed.assert_awaited_once_with(b"package-photo")
