"""catalog: 写真から類似の茶葉を探すユースケース（docs/spec.md の「画像検索」）。"""

from server.modules.catalog.domain.similar_tea import SimilarTea
from server.modules.catalog.ports import ImageEmbedder, SimilarTeaFinder

DEFAULT_LIMIT = 5


async def find_similar_teas_by_photo(
    photo: bytes,
    *,
    embedder: ImageEmbedder,
    finder: SimilarTeaFinder,
    limit: int = DEFAULT_LIMIT,
) -> list[SimilarTea]:
    """失敗したら ImageEmbeddingError がそのまま伝わる（呼び出し元が手当てする）。"""
    embedding = await embedder.embed(photo)
    results = await finder.find_similar(embedding, limit=limit)
    return sorted(results, key=lambda tea: tea.score, reverse=True)[:limit]
