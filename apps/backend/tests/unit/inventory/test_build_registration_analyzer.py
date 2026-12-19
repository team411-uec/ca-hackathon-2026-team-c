"""写真登録の依存先がリクエスト単位で組み立てられることを確認する。"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from psycopg import AsyncConnection

from server import main

USER_ID = "user-1"
JAN_CODE = "4901234567894"
PHOTO = b"photo"
PHOTO_URL = "https://storage.example.test/photo?token=signed"


@pytest.fixture
def registration_dependencies(monkeypatch):
    jan_search = Mock(return_value=AsyncMock(return_value="matched-tea"))
    photo_search = Mock(
        return_value=AsyncMock(return_value=[SimpleNamespace(tea_id="similar-tea", score=0.9)])
    )
    monkeypatch.setattr(main, "build_registration_jan_search", jan_search)
    monkeypatch.setattr(main, "build_registration_photo_search", photo_search)
    return SimpleNamespace(
        db=Mock(spec=AsyncConnection),
        embedder=Mock(),
        save_photo=AsyncMock(return_value=PHOTO_URL),
        lookup_product=AsyncMock(return_value=None),
        allow_photo_read=AsyncMock(return_value=True),
        read_photo=AsyncMock(return_value={"name": "アールグレイ"}),
        jan_search=jan_search,
        photo_search=photo_search,
    )


@pytest.fixture
def registration_analyzer(registration_dependencies):
    from server.main import build_registration_analyzer

    deps = registration_dependencies
    return build_registration_analyzer(
        deps.db,
        user_id=USER_ID,
        embedder=deps.embedder,
        save_photo=deps.save_photo,
        lookup_product=deps.lookup_product,
        allow_photo_read=deps.allow_photo_read,
        read_photo=deps.read_photo,
    )


async def test_uses_request_database_and_user_for_jan_match(
    registration_analyzer, registration_dependencies
):
    # リクエストの利用者と DB 接続で JAN を検索し、一致した茶葉を返す。
    deps = registration_dependencies

    result = await registration_analyzer(photo=PHOTO, jan_code=JAN_CODE)

    assert result.matched_tea_id == "matched-tea"
    assert result.photo_url == PHOTO_URL
    deps.jan_search.assert_called_once_with(deps.db, user_id=USER_ID)
    deps.jan_search.return_value.assert_awaited_once_with(JAN_CODE)
    deps.photo_search.return_value.assert_not_awaited()
    deps.save_photo.assert_awaited_once_with(PHOTO, user_id=USER_ID)


async def test_uses_request_image_search_and_draft_reading_without_jan(
    registration_analyzer, registration_dependencies
):
    # JAN がない場合は画像検索と読み取りを呼び、類似候補と下書きを返す。
    deps = registration_dependencies

    result = await registration_analyzer(photo=PHOTO, jan_code=None)

    assert [tea.tea_id for tea in result.similar_teas] == ["similar-tea"]
    assert result.draft == {"name": "アールグレイ"}
    deps.photo_search.assert_called_once_with(deps.db, user_id=USER_ID, embedder=deps.embedder)
    deps.photo_search.return_value.assert_awaited_once_with(PHOTO, limit=5)
    deps.jan_search.return_value.assert_not_awaited()
    deps.allow_photo_read.assert_awaited_once_with(USER_ID)
    deps.read_photo.assert_awaited_once_with(PHOTO)
