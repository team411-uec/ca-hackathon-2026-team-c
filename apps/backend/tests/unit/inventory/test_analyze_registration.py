"""写真登録の解析で、既存の茶葉と新規登録の下書きを返す条件を確認する。"""

from functools import partial
from importlib import import_module
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

PHOTO = b"package-photo"
USER_ID = "user-1"
JAN_CODE = "4901234567894"
PHOTO_URL = "https://storage.example.test/photo?token=signed"


@pytest.fixture
def analyze_registration():
    module = import_module("server.modules.inventory.application.analyze_registration")
    return module.analyze_registration


@pytest.fixture
def dependencies():
    return {
        "save_photo": AsyncMock(return_value=PHOTO_URL),
        "find_tea_by_jan": AsyncMock(return_value=None),
        "find_similar_teas": AsyncMock(return_value=[]),
        "lookup_product": AsyncMock(return_value={}),
        "allow_photo_read": AsyncMock(return_value=True),
        "read_photo": AsyncMock(return_value={"name": "アールグレイ"}),
    }


async def test_returns_matching_tea_when_jan_is_registered(analyze_registration, dependencies):
    # JAN が一致したら、写真を保存し、一致した茶葉を返して解析を終える。
    dependencies["find_tea_by_jan"].return_value = "matched-tea"

    result = await analyze_registration(
        user_id=USER_ID, photo=PHOTO, jan_code=JAN_CODE, **dependencies
    )

    assert result.matched_tea_id == "matched-tea"
    assert result.photo_url == PHOTO_URL
    assert not result.similar_teas
    assert result.draft is None
    dependencies["save_photo"].assert_awaited_once_with(PHOTO, user_id=USER_ID)
    dependencies["find_tea_by_jan"].assert_awaited_once_with(JAN_CODE)
    dependencies["find_similar_teas"].assert_not_awaited()
    dependencies["lookup_product"].assert_not_awaited()
    dependencies["allow_photo_read"].assert_not_awaited()
    dependencies["read_photo"].assert_not_awaited()


async def test_returns_similar_teas_with_draft_when_jan_is_omitted(
    analyze_registration, dependencies
):
    # JAN がなければ、写真の類似候補と新規登録用の下書きを一緒に返す。
    candidate = SimpleNamespace(tea_id="similar-tea", score=0.9)
    dependencies["find_similar_teas"].return_value = [candidate]

    result = await analyze_registration(user_id=USER_ID, photo=PHOTO, **dependencies)

    assert result.matched_tea_id is None
    assert [(tea.tea_id, tea.score) for tea in result.similar_teas] == [("similar-tea", 0.9)]
    assert result.draft["name"] == "アールグレイ"
    dependencies["find_tea_by_jan"].assert_not_awaited()
    dependencies["find_similar_teas"].assert_awaited_once_with(PHOTO, limit=5)
    dependencies["lookup_product"].assert_not_awaited()


async def test_returns_new_draft_when_no_similar_tea_is_found(analyze_registration, dependencies):
    # 写真の類似候補がなくても、読み取った情報を新規登録用の下書きとして返す。
    result = await analyze_registration(user_id=USER_ID, photo=PHOTO, **dependencies)

    assert result.matched_tea_id is None
    assert not result.similar_teas
    assert result.draft["name"] == "アールグレイ"
    assert result.photo_url == PHOTO_URL
    dependencies["allow_photo_read"].assert_awaited_once_with(USER_ID)
    dependencies["read_photo"].assert_awaited_once_with(PHOTO)


async def test_returns_catalog_photo_search_results_with_draft(analyze_registration, dependencies):
    # catalog の公開窓口を通じて画像を検索し、上位5件と下書きを返す。
    from server.modules.catalog.api import find_similar_teas_by_photo

    embedding = [0.1, 0.2]
    embedder = Mock(embed=AsyncMock(return_value=embedding))
    finder = Mock(
        find_similar=AsyncMock(
            return_value=[
                SimpleNamespace(tea_id=f"tea-{rank}", score=rank / 10) for rank in range(1, 7)
            ]
        )
    )
    dependencies["find_similar_teas"] = partial(
        find_similar_teas_by_photo, embedder=embedder, finder=finder
    )

    result = await analyze_registration(user_id=USER_ID, photo=PHOTO, **dependencies)

    assert [tea.tea_id for tea in result.similar_teas] == [
        "tea-6",
        "tea-5",
        "tea-4",
        "tea-3",
        "tea-2",
    ]
    assert result.draft["name"] == "アールグレイ"
    embedder.embed.assert_awaited_once_with(PHOTO)
    finder.find_similar.assert_awaited_once_with(embedding, limit=5)
