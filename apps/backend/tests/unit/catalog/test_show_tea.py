"""GET /teas/{tea_id} のユースケース（show_tea）のテスト。偽の repository を使う。

未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

import asyncio
from uuid import UUID, uuid4

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.fakes.catalog import FakeTeaRepository, make_tea

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


def test_show_tea_returns_shared_tea() -> None:
    # 共有の茶葉は、誰でも詳細を見られる。
    from server.modules.catalog.application.show_tea import show_tea

    shared = make_tea(name="ダージリン", owner_user_id=None)
    repository = FakeTeaRepository([shared])

    assert asyncio.run(show_tea(ME, shared.id, teas=repository)) == shared


def test_show_tea_returns_own_private_tea() -> None:
    # 自分専用の茶葉は、本人なら詳細を見られる。
    from server.modules.catalog.application.show_tea import show_tea

    mine = make_tea(name="マイブレンド", owner_user_id=ME)
    repository = FakeTeaRepository([mine])

    assert asyncio.run(show_tea(ME, mine.id, teas=repository)) == mine


def test_show_tea_hides_others_private_tea_as_not_found() -> None:
    # 他人の専用茶葉は、存在しないものとして TeaNotFound にする（HTTP では 404）。
    from server.modules.catalog.application.show_tea import show_tea
    from server.modules.catalog.domain.tea import TeaNotFound

    others = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    repository = FakeTeaRepository([others])

    with pytest.raises(TeaNotFound):
        asyncio.run(show_tea(ME, others.id, teas=repository))


def test_show_tea_raises_not_found_for_unknown_id() -> None:
    # 存在しないIDは TeaNotFound にする。
    from server.modules.catalog.application.show_tea import show_tea
    from server.modules.catalog.domain.tea import TeaNotFound

    repository = FakeTeaRepository([make_tea(name="セイロン", owner_user_id=None)])

    with pytest.raises(TeaNotFound):
        asyncio.run(show_tea(ME, uuid4(), teas=repository))


@given(owner_id=st.none() | st.uuids(), viewer_id=st.uuids())
def test_show_tea_reveals_tea_only_when_shared_or_owned(
    owner_id: UUID | None, viewer_id: UUID
) -> None:
    # どんな所有者・閲覧者の組でも、共有か本人のときだけ返し、それ以外は TeaNotFound にする。
    from server.modules.catalog.application.show_tea import show_tea
    from server.modules.catalog.domain.tea import TeaNotFound

    tea = make_tea(name="アッサム", owner_user_id=owner_id)
    repository = FakeTeaRepository([tea])

    if owner_id is None or owner_id == viewer_id:
        assert asyncio.run(show_tea(viewer_id, tea.id, teas=repository)) == tea
    else:
        with pytest.raises(TeaNotFound):
            asyncio.run(show_tea(viewer_id, tea.id, teas=repository))
