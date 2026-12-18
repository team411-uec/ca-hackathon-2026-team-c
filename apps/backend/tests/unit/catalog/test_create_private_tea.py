"""POST /teas のユースケース（create_private_tea）のテスト。偽の repository を使う。

未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

import asyncio
from uuid import UUID

import pytest

from tests.fakes.catalog import FakeTeaRepository

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


def test_create_private_tea_sets_authenticated_user_as_owner() -> None:
    # 手入力の茶葉は、作った本人のIDを所有者にして保存する（共有の茶葉にはしない）。
    from server.modules.catalog.application.create_private_tea import create_private_tea
    from server.modules.catalog.domain.tea import NewTea

    repository = FakeTeaRepository()
    draft = NewTea(name="祖母のブレンド", form="leaf")

    tea = asyncio.run(create_private_tea(ME, draft, teas=repository))

    assert tea.owner_user_id == ME
    assert repository.created == [(ME, draft)]
    assert repository.teas[tea.id] == tea


def test_create_private_tea_keeps_all_entered_values() -> None:
    # 入力した任意項目も、そのまま茶葉に入る。
    from server.modules.catalog.application.create_private_tea import create_private_tea
    from server.modules.catalog.domain.tea import NewTea

    repository = FakeTeaRepository()
    draft = NewTea(
        name="ホテルのアメニティ",
        form="teabag",
        maker="ホテル紅茶",
        jan_code="4901234567894",
        net_weight_g=2.0,
        pieces_per_package=1,
        flavor_type="flavoured",
        flavor_name="ベルガモット",
        origin_country="スリランカ",
        origin_region="ウバ",
        elevation_m=1500,
        liquor_color="明るい赤褐色",
        mouthfeel="すっきり",
        rarity=2,
        seasonal_flush="クオリティシーズン",
        has_tips=False,
        caffeine_mg=30.0,
        brew_temp_c=95,
        brew_time_sec=180,
        leaf_g_per_cup=2.5,
        recommended_styles=("straight", "milk"),
        tags=("アールグレイ", "旅先"),
        description="旅行先でもらった1袋",
    )

    tea = asyncio.run(create_private_tea(ME, draft, teas=repository))

    assert (tea.name, tea.form, tea.maker, tea.jan_code) == (
        "ホテルのアメニティ",
        "teabag",
        "ホテル紅茶",
        "4901234567894",
    )
    assert (tea.net_weight_g, tea.pieces_per_package, tea.caffeine_mg) == (2.0, 1, 30.0)
    assert (tea.flavor_type, tea.flavor_name) == ("flavoured", "ベルガモット")
    assert (tea.origin_country, tea.origin_region, tea.elevation_m) == ("スリランカ", "ウバ", 1500)
    assert (tea.liquor_color, tea.mouthfeel, tea.rarity) == ("明るい赤褐色", "すっきり", 2)
    assert (tea.seasonal_flush, tea.has_tips) == ("クオリティシーズン", False)
    assert (tea.brew_temp_c, tea.brew_time_sec, tea.leaf_g_per_cup) == (95, 180, 2.5)
    assert tea.recommended_styles == ("straight", "milk")
    assert tea.tags == ("アールグレイ", "旅先")
    assert tea.description == "旅行先でもらった1袋"


def test_created_private_tea_is_hidden_from_other_users() -> None:
    # 作った専用の茶葉は、他人の検索にも詳細にも出ない（完了条件）。
    from server.modules.catalog.application.create_private_tea import create_private_tea
    from server.modules.catalog.application.search_teas import search_teas
    from server.modules.catalog.application.show_tea import show_tea
    from server.modules.catalog.domain.tea import NewTea, TeaNotFound

    repository = FakeTeaRepository()
    tea = asyncio.run(
        create_private_tea(ME, NewTea(name="内緒のブレンド", form="leaf"), teas=repository)
    )

    others_result = asyncio.run(search_teas(OTHER, "内緒", teas=repository))
    my_result = asyncio.run(search_teas(ME, "内緒", teas=repository))

    assert others_result == []
    assert [found.id for found in my_result] == [tea.id]
    with pytest.raises(TeaNotFound):
        asyncio.run(show_tea(OTHER, tea.id, teas=repository))
