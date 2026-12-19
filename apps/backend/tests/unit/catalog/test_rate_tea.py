"""PUT /teas/{tea_id}/rating のユースケース（rate_tea）のテスト。偽の repository を使う。

未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

import asyncio
from uuid import UUID

from tests.fakes.catalog import FakeRatingRepository, FakeTeaRepository, make_tea

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


def test_rate_tea_saves_stars_and_memo_for_a_visible_tea() -> None:
    # 見える茶葉には、星とメモをそのまま保存できる。
    from server.modules.catalog.application.rate_tea import rate_tea

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    ratings = FakeRatingRepository()

    rating = asyncio.run(rate_tea(ME, tea.id, stars=3, memo="おいしい", teas=teas, ratings=ratings))

    assert (rating.user_id, rating.tea_id, rating.stars, rating.memo) == (ME, tea.id, 3, "おいしい")
    assert ratings.upsert_calls == [(ME, tea.id, 3, "おいしい")]


def test_rate_tea_allows_omitting_memo() -> None:
    # メモは省略できる（None のまま保存する）。
    from server.modules.catalog.application.rate_tea import rate_tea

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    ratings = FakeRatingRepository()

    rating = asyncio.run(rate_tea(ME, tea.id, stars=1, memo=None, teas=teas, ratings=ratings))

    assert rating.memo is None


def test_rate_tea_raises_tea_not_found_for_unknown_tea() -> None:
    # 存在しない茶葉には評価を付けられない。
    from server.modules.catalog.application.rate_tea import rate_tea
    from server.modules.catalog.domain.tea import TeaNotFound

    teas = FakeTeaRepository()
    ratings = FakeRatingRepository()

    try:
        asyncio.run(rate_tea(ME, UUID(int=0), stars=2, memo=None, teas=teas, ratings=ratings))
    except TeaNotFound:
        pass
    else:
        raise AssertionError("TeaNotFound を送出しなかった")
    assert ratings.upsert_calls == []


def test_rate_tea_raises_tea_not_found_for_others_private_tea() -> None:
    # 他人の専用茶葉にも評価を付けられない（存在しない茶葉と区別しない）。
    from server.modules.catalog.application.rate_tea import rate_tea
    from server.modules.catalog.domain.tea import TeaNotFound

    teas = FakeTeaRepository([make_tea(name="他人のブレンド", owner_user_id=OTHER)])
    [tea] = teas.teas.values()
    ratings = FakeRatingRepository()

    try:
        asyncio.run(rate_tea(ME, tea.id, stars=2, memo=None, teas=teas, ratings=ratings))
    except TeaNotFound:
        pass
    else:
        raise AssertionError("TeaNotFound を送出しなかった")
    assert ratings.upsert_calls == []
