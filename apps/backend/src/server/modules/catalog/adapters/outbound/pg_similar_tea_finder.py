"""catalog: SimilarTeaFinder の pgvector 実装（issue #25）。

tea_images.embedding を使い、コサイン類似度が高い茶葉を上位から返す。
1 つの茶葉に複数の写真があるときは、最も近い写真の類似度で代表させる。
"""

from pgvector import Vector

from server.modules.catalog.domain.similar_tea import SimilarTea
from server.shared.db import Connection

_QUERY = """
    select images.tea_id, max(1 - (images.embedding <=> %(embedding)s)) as score
    from tea_images as images
    join teas as tea on tea.id = images.tea_id
    where images.embedding is not null
      and (tea.owner_user_id is null or tea.owner_user_id = %(user_id)s)
    group by images.tea_id
    order by score desc, images.tea_id
    limit %(limit)s
"""


class PgSimilarTeaFinder:
    def __init__(self, connection: Connection, *, user_id: str | None = None) -> None:
        self._connection = connection
        self._user_id = user_id

    async def find_similar(self, embedding: list[float], *, limit: int) -> list[SimilarTea]:
        cursor = await self._connection.execute(
            _QUERY, {"embedding": Vector(embedding), "limit": limit, "user_id": self._user_id}
        )
        rows = await cursor.fetchall()
        return [SimilarTea(tea_id=str(tea_id), score=float(score)) for tea_id, score in rows]
