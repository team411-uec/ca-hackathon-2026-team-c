"""POST /v1/teas/search-by-image の HTTP レベルのテスト（issue #47）。

ImageEmbedder・SimilarTeaFinder・TeaRepository はすべて偽物に差し替える。
"""

import dataclasses
from collections.abc import AsyncIterator, Iterator
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.catalog.domain.similar_tea import SimilarTea
from server.modules.catalog.ports import CatalogAdapters, ImageEmbeddingError
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
from tests.fakes.catalog import FakeTeaRepository, make_tea

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


class FakeImageEmbedder:
    def __init__(self, embedding: list[float] | None = None, *, error: Exception | None = None):
        self.embedding = embedding or [0.1, 0.2]
        self.error = error
        self.received_photos: list[bytes] = []

    async def embed(self, photo: bytes) -> list[float]:
        self.received_photos.append(photo)
        if self.error is not None:
            raise self.error
        return self.embedding


class FakeSimilarTeaFinder:
    def __init__(self, results: list[SimilarTea] | None = None):
        self.results = results or []

    async def find_similar(self, embedding: list[float], *, limit: int) -> list[SimilarTea]:
        return self.results


@dataclasses.dataclass
class SearchByImageApi:
    client: TestClient
    teas: FakeTeaRepository
    embedder: FakeImageEmbedder
    finder: FakeSimilarTeaFinder


@pytest.fixture
def api() -> Iterator[SearchByImageApi]:
    test_app = create_app()
    teas = FakeTeaRepository()
    embedder = FakeImageEmbedder()
    finder = FakeSimilarTeaFinder()
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: teas,
        "image_embedder": lambda: embedder,
        "similar_teas": lambda _connection: finder,
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: ME

    with TestClient(test_app) as client:
        yield SearchByImageApi(client=client, teas=teas, embedder=embedder, finder=finder)


def _search(api: SearchByImageApi) -> Any:
    return api.client.post(
        "/v1/teas/search-by-image", files={"photo": ("sachet.jpg", b"fake-bytes", "image/jpeg")}
    )


def test_returns_matched_teas_ordered_by_score(api: SearchByImageApi) -> None:
    # 写真から似た茶葉を上位数件、スコアの高い順に返す。
    high = make_tea(name="高スコア", owner_user_id=None)
    low = make_tea(name="低スコア", owner_user_id=None)
    api.teas.add(high)
    api.teas.add(low)
    api.finder.results = [
        SimilarTea(tea_id=str(low.id), score=0.5),
        SimilarTea(tea_id=str(high.id), score=0.9),
    ]

    response = _search(api)

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [str(high.id), str(low.id)]
    assert api.embedder.received_photos == [b"fake-bytes"]


def test_excludes_others_private_teas(api: SearchByImageApi) -> None:
    # 検索用ベクトルは全ユーザーで共有するが、一致したのが他人の専用茶葉なら応答から除く。
    mine = make_tea(name="自分の茶葉", owner_user_id=ME)
    others = make_tea(name="他人の茶葉", owner_user_id=OTHER)
    api.teas.add(mine)
    api.teas.add(others)
    api.finder.results = [
        SimilarTea(tea_id=str(others.id), score=0.9),
        SimilarTea(tea_id=str(mine.id), score=0.5),
    ]

    response = _search(api)

    assert response.status_code == 200
    body = response.json()
    assert {item["id"] for item in body} == {str(mine.id)}


def test_response_item_has_no_image_or_storage_fields(api: SearchByImageApi) -> None:
    # 応答には茶葉の情報だけを含み、画像のURL・保存先は含まない
    # （完了条件：他人の画像URLが含まれない）。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)
    api.finder.results = [SimilarTea(tea_id=str(tea.id), score=0.9)]

    response = _search(api)

    assert response.status_code == 200
    [item] = response.json()
    assert not any("image" in key or "storage" in key or "url" in key for key in item)


def test_skips_tea_ids_that_no_longer_exist(api: SearchByImageApi) -> None:
    # 茶葉が消えていた場合は、404にせず結果から除く。
    api.finder.results = [SimilarTea(tea_id=str(uuid4()), score=0.9)]

    response = _search(api)

    assert response.status_code == 200
    assert response.json() == []


def test_embedding_failure_is_503(api: SearchByImageApi) -> None:
    # SigLIP 2 の推論が技術的な理由で失敗したら、503 を返す。
    api.embedder.error = ImageEmbeddingError("model failed to load")

    response = _search(api)

    assert response.status_code == 503


def test_requires_photo_field(api: SearchByImageApi) -> None:
    # photo がなければ 422 にする。
    response = api.client.post("/v1/teas/search-by-image")

    assert response.status_code == 422


def test_requires_authentication() -> None:
    # Authorization ヘッダーがなければ 401 を返す。
    test_app = create_app()
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: FakeTeaRepository(),
        "image_embedder": lambda: FakeImageEmbedder(),
        "similar_teas": lambda _connection: FakeSimilarTeaFinder(),
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db

    with TestClient(test_app) as client:
        response = client.post(
            "/v1/teas/search-by-image",
            files={"photo": ("sachet.jpg", b"fake-bytes", "image/jpeg")},
        )

    assert response.status_code == 401
