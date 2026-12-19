"""写真登録 API から検索・下書き・利用上限の分岐を確認する。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from server import main
from server.main import configure_registration, create_app
from server.shared.db import get_db

PATH = "/v1/registrations/analyze"
JAN = "4901234567894"
USER_ID = "user-1"
PHOTO = b"photo"
PHOTO_URL = "https://storage.example.test/photo?token=signed"


@pytest.fixture
def registration_flow(monkeypatch):
    db = Mock()
    deps = SimpleNamespace(
        authenticate=AsyncMock(return_value=USER_ID),
        embedder=Mock(),
        save_photo=AsyncMock(return_value=PHOTO_URL),
        lookup_product=AsyncMock(return_value={"name": "商品名"}),
        allow_photo_read=AsyncMock(return_value=True),
        read_photo=AsyncMock(return_value={"name": "AI 推定名", "maker": "メーカー"}),
        find_tea_by_jan=AsyncMock(return_value=None),
        find_similar_teas=AsyncMock(return_value=[]),
    )
    deps.build_photo_search = Mock(return_value=deps.find_similar_teas)
    monkeypatch.setattr(
        main, "build_registration_jan_search", Mock(return_value=deps.find_tea_by_jan)
    )
    monkeypatch.setattr(main, "build_registration_photo_search", deps.build_photo_search)
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    configure_registration(
        app,
        authenticate=deps.authenticate,
        embedder=deps.embedder,
        save_photo=deps.save_photo,
        lookup_product=deps.lookup_product,
        allow_photo_read=deps.allow_photo_read,
        read_photo=deps.read_photo,
    )
    with TestClient(app) as client:
        yield client, db, deps


def post_photo(client: TestClient, jan_code: str | None = None):
    return client.post(
        PATH,
        headers={"Authorization": "Bearer test-token"},
        files={"photo": ("photo.jpg", PHOTO, "image/jpeg")},
        data={"jan_code": jan_code} if jan_code is not None else None,
    )


@pytest.mark.parametrize("has_candidate", [True, False], ids=["similar", "new"])
def test_registration_searches_by_photo_and_returns_a_draft(registration_flow, has_candidate):
    # JAN がなければ認証済み利用者の画像検索を使い、候補の有無にかかわらず下書きを返す。
    client, db, deps = registration_flow
    candidates = [SimpleNamespace(tea_id="tea-2", score=0.8)] if has_candidate else []
    deps.find_similar_teas.return_value = candidates

    response = post_photo(client)

    assert response.status_code == 200
    body = response.json()
    assert body["similar_teas"] == [vars(candidate) for candidate in candidates]
    assert body["draft"] == {"name": "AI 推定名", "maker": "メーカー"}
    deps.authenticate.assert_awaited_once_with("test-token")
    deps.build_photo_search.assert_called_once_with(db, user_id=USER_ID, embedder=deps.embedder)
    deps.find_similar_teas.assert_awaited_once_with(PHOTO, limit=5)
    deps.lookup_product.assert_not_awaited()


def test_registration_keeps_product_information_and_fills_only_gaps(registration_flow):
    # JAN が未登録なら商品検索を使い、画像の読み取りでは空欄だけを補う。
    client, _, deps = registration_flow

    response = post_photo(client, JAN)

    assert response.status_code == 200
    assert response.json()["draft"] == {"jan_code": JAN, "name": "商品名", "maker": "メーカー"}
    deps.lookup_product.assert_awaited_once_with(JAN)
    deps.allow_photo_read.assert_awaited_once_with(USER_ID)
    deps.read_photo.assert_awaited_once_with(PHOTO)


def test_registration_keeps_the_partial_draft_when_ai_is_disabled(registration_flow):
    # 月の上限に達した場合は AI を使わず、商品情報を残して手入力に進める。
    client, _, deps = registration_flow
    deps.allow_photo_read.return_value = False

    response = post_photo(client, JAN)

    assert response.status_code == 200
    assert response.json()["ai_disabled"] is True
    assert response.json()["draft"] == {"jan_code": JAN, "name": "商品名"}
    deps.read_photo.assert_not_awaited()


def test_registration_returns_429_when_the_daily_budget_is_exhausted(registration_flow):
    # 日の上限で利用を拒否されたら 429 を返し、写真は読み取らない。
    client, _, deps = registration_flow
    deps.allow_photo_read.side_effect = HTTPException(status_code=429, detail="Daily AI limit")

    response = post_photo(client, JAN)

    assert response.status_code == 429
    deps.read_photo.assert_not_awaited()
