"""catalog: 写真から類似の茶葉を探すユースケース（docs/spec.md の「画像検索」）。

ImageEmbedder・SimilarTeaFinder はどちらもポートの偽物に差し替える。
実際の SigLIP 2 による埋め込みと pgvector への問い合わせは、別途アダプタ側のテストで扱う。
"""

import pytest

from server.modules.catalog.application.find_similar_teas_by_photo import (
    find_similar_teas_by_photo,
)
from server.modules.catalog.domain.similar_tea import SimilarTea
from server.modules.catalog.ports import ImageEmbeddingError


class FakeImageEmbedder:
    def __init__(self, embedding):
        self.embedding = embedding
        self.received_photo = None

    async def embed(self, photo):
        self.received_photo = photo
        return self.embedding


class FailingImageEmbedder:
    """モデルの読み込み失敗・推論クラッシュ・タイムアウトなど、技術的障害を模す。"""

    async def embed(self, photo):
        raise ImageEmbeddingError("embedding failed")


class FakeSimilarTeaFinder:
    def __init__(self, results):
        self.results = results
        self.received_embedding = None
        self.received_limit = None

    async def find_similar(self, embedding, *, limit):
        self.received_embedding = embedding
        self.received_limit = limit
        return self.results


async def test_passes_embedded_vector_to_finder():
    embedding = [0.1, 0.2, 0.3]
    embedder = FakeImageEmbedder(embedding)
    finder = FakeSimilarTeaFinder([])

    await find_similar_teas_by_photo(b"photo-bytes", embedder=embedder, finder=finder)

    assert embedder.received_photo == b"photo-bytes"
    assert finder.received_embedding == embedding


async def test_returns_results_sorted_by_score_descending():
    embedder = FakeImageEmbedder([0.1, 0.2, 0.3])
    finder = FakeSimilarTeaFinder(
        [
            SimilarTea(tea_id="low", score=0.5),
            SimilarTea(tea_id="high", score=0.9),
            SimilarTea(tea_id="mid", score=0.7),
        ]
    )

    result = await find_similar_teas_by_photo(b"photo-bytes", embedder=embedder, finder=finder)

    assert [tea.tea_id for tea in result] == ["high", "mid", "low"]


async def test_truncates_results_to_requested_limit():
    embedder = FakeImageEmbedder([0.1])
    finder = FakeSimilarTeaFinder([SimilarTea(tea_id=str(i), score=float(i)) for i in range(10)])

    result = await find_similar_teas_by_photo(
        b"photo-bytes", embedder=embedder, finder=finder, limit=3
    )

    assert len(result) == 3
    assert finder.received_limit == 3


async def test_returns_empty_list_when_no_similar_teas_found():
    embedder = FakeImageEmbedder([0.1])
    finder = FakeSimilarTeaFinder([])

    result = await find_similar_teas_by_photo(b"photo-bytes", embedder=embedder, finder=finder)

    assert result == []


async def test_propagates_embedding_failure_instead_of_treating_it_as_no_results():
    embedder = FailingImageEmbedder()
    finder = FakeSimilarTeaFinder([])

    with pytest.raises(ImageEmbeddingError):
        await find_similar_teas_by_photo(b"photo-bytes", embedder=embedder, finder=finder)
