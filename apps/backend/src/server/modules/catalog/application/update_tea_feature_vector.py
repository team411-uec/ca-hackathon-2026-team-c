"""catalog: 茶葉の説明文テキスト埋め込みの更新（issue #51）。"""

import uuid
from typing import Any

from pgvector import Vector

from server.modules.catalog.domain.build_tea_feature_text import TEXT_FIELDS, build_tea_feature_text
from server.modules.catalog.domain.tea import Tea
from server.modules.catalog.ports import TextEmbedder
from server.shared.db import Connection

_UPSERT = """
    insert into tea_feature_vectors (tea_id, source_text, embedding)
    values (%(tea_id)s, %(source_text)s, %(embedding)s)
    on conflict (tea_id) do update
    set source_text = excluded.source_text, embedding = excluded.embedding, updated_at = now()
"""


async def update_tea_feature_vector(
    tea_id: uuid.UUID, connection: Connection, embedder: TextEmbedder
) -> None:
    """茶葉の説明文から文章を組み立て、埋め込みベクトルを tea_feature_vectors に保存する。

    既にベクトルがあれば、新しい文章・ベクトルで上書きする。

    Parameters
    ----------
    tea_id : uuid.UUID
        対象の茶葉のID。
    connection : Connection
        呼び出し元のトランザクションに参加する接続。
    embedder : TextEmbedder
        文章をベクトルに変換してほしいポート。
    """
    columns = (*TEXT_FIELDS, "tags", "description")
    cursor = await connection.execute(
        f"select {', '.join(columns)} from teas where id = %(tea_id)s", {"tea_id": tea_id}
    )
    row = await cursor.fetchone()
    if row is None:
        return

    *text_field_values, tags, description = row
    fields: dict[str, Any] = dict(zip(TEXT_FIELDS, text_field_values, strict=True))
    tea = Tea(
        id=tea_id,
        owner_user_id=None,
        tags=tuple(tags or ()),
        description=description,
        **fields,
    )

    text = build_tea_feature_text(tea)
    embedding = await embedder.embed(text)

    await connection.execute(
        _UPSERT,
        {"tea_id": tea_id, "source_text": text, "embedding": Vector(embedding)},
    )
