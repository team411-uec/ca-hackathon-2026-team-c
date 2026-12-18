"""catalog: 茶葉の説明文テキスト埋め込み（issue #51）の保存。

tea_feature_vectors（tea_id 主キー、embedding vector(1024)）への upsert を、実際の DB で検証する。
"""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import pytest
from pgvector.psycopg import register_vector_async
from psycopg import AsyncConnection

from server.modules.catalog.application.update_tea_feature_vector import (
    update_tea_feature_vector,
)

pytestmark = pytest.mark.integration


def _vector(dominant_index: int) -> list[float]:
    """1 か所だけ 1.0 で、残りが 0.0 の 1024 次元ベクトル。"""
    vector = [0.0] * 1024
    vector[dominant_index] = 1.0
    return vector


class _FakeEmbedder:
    def __init__(self, response: list[float]) -> None:
        self._response = response
        self.calls: list[str] = []

    async def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        return self._response


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    await register_vector_async(conn)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


async def _insert_tea(connection: AsyncConnection) -> uuid.UUID:
    tea_id = uuid.uuid4()
    await connection.execute(
        "insert into teas (id, name, form) values (%s, 'おーいお茶', 'leaf')", (tea_id,)
    )
    return tea_id


async def _fetch_feature_vector(connection: AsyncConnection, tea_id: uuid.UUID) -> Any:
    return await (
        await connection.execute(
            "select source_text, embedding from tea_feature_vectors where tea_id = %s", (tea_id,)
        )
    ).fetchone()


# 新しい茶葉には tea_feature_vectors の行が新しく作られる
async def test_creates_a_feature_vector_for_a_new_tea(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection)
    embedder = _FakeEmbedder(_vector(0))

    await update_tea_feature_vector(tea_id, connection, embedder)

    row = await _fetch_feature_vector(connection, tea_id)
    assert row is not None
    source_text, embedding = row
    assert "おーいお茶" in source_text
    assert embedding.to_list() == _vector(0)


# 茶葉の説明文から組み立てたテキストが、埋め込みに渡される
async def test_embeds_the_text_built_from_the_tea(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection)
    embedder = _FakeEmbedder(_vector(0))

    await update_tea_feature_vector(tea_id, connection, embedder)

    assert "おーいお茶" in embedder.calls[0]
    assert "leaf" in embedder.calls[0]


# 既にベクトルがある茶葉は、新しい値に更新される（行は増えない）
async def test_updates_the_existing_feature_vector(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection)
    await update_tea_feature_vector(tea_id, connection, _FakeEmbedder(_vector(0)))

    await update_tea_feature_vector(tea_id, connection, _FakeEmbedder(_vector(1)))

    rows = await (
        await connection.execute(
            "select embedding from tea_feature_vectors where tea_id = %s", (tea_id,)
        )
    ).fetchall()
    assert len(rows) == 1
    assert rows[0][0].to_list() == _vector(1)


# 呼び出し元がロールバックすると、tea_feature_vectors への書き込みも残らない
async def test_rolls_back_together_with_the_callers_transaction(
    connection: AsyncConnection,
) -> None:
    tea_id = await _insert_tea(connection)
    embedder = _FakeEmbedder(_vector(0))

    await update_tea_feature_vector(tea_id, connection, embedder)
    await connection.rollback()

    row = await _fetch_feature_vector(connection, tea_id)
    assert row is None
