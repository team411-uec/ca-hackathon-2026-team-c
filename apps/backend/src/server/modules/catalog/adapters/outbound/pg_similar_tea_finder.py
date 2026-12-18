"""catalog: SimilarTeaFinder の pgvector 実装（issue #25）。

tea_images.embedding を使い、コサイン類似度が高い茶葉を上位から返す。
1 つの茶葉に複数の写真があるときは、最も近い写真の類似度で代表させる。
"""

from pgvector import Vector

from server.modules.catalog.domain.similar_tea import SimilarTea
from server.shared.db import Connection

_QUERY = """
    select tea_id, max(1 - (embedding <=> %(embedding)s)) as score
    from tea_images
    where embedding is not null
    group by tea_id
    order by score desc
    limit %(limit)s
"""


class PgSimilarTeaFinder:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def find_similar(self, embedding: list[float], *, limit: int) -> list[SimilarTea]:
        cursor = await self._connection.execute(
            _QUERY, {"embedding": Vector(embedding), "limit": limit}
        )
        rows = await cursor.fetchall()
        return [SimilarTea(tea_id=str(tea_id), score=float(score)) for tea_id, score in rows]
