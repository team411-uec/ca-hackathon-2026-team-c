"""茶葉の見える範囲（共有の茶葉は全員、専用の茶葉は本人だけ）を決める純粋な関数のテスト。

docs/spec.md の「茶葉を探す・手入力で登録」: 手入力の茶葉は本人以外には見せない。
未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

from uuid import UUID

from hypothesis import assume, given
from hypothesis import strategies as st

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


def test_shared_tea_is_visible_to_anyone() -> None:
    # 所有者のない（共有の）茶葉は、誰が見ても見える。
    from server.modules.catalog.domain.tea import is_visible_to

    assert is_visible_to(None, ME) is True


def test_own_private_tea_is_visible_to_owner() -> None:
    # 自分が作った専用の茶葉は、本人には見える。
    from server.modules.catalog.domain.tea import is_visible_to

    assert is_visible_to(ME, ME) is True


def test_others_private_tea_is_hidden() -> None:
    # 他人が作った専用の茶葉は見えない。
    from server.modules.catalog.domain.tea import is_visible_to

    assert is_visible_to(OTHER, ME) is False


@given(viewer_id=st.uuids())
def test_shared_tea_is_visible_to_any_viewer(viewer_id: UUID) -> None:
    # どのユーザーIDから見ても、共有の茶葉は見える。
    from server.modules.catalog.domain.tea import is_visible_to

    assert is_visible_to(None, viewer_id) is True


@given(owner_id=st.uuids(), viewer_id=st.uuids())
def test_private_tea_is_visible_only_when_viewer_is_owner(owner_id: UUID, viewer_id: UUID) -> None:
    # 専用の茶葉は、閲覧者が所有者と同じときだけ見える。
    from server.modules.catalog.domain.tea import is_visible_to

    assert is_visible_to(owner_id, viewer_id) is (owner_id == viewer_id)


@given(owner_id=st.uuids(), viewer_id=st.uuids())
def test_private_tea_of_different_user_is_never_visible(owner_id: UUID, viewer_id: UUID) -> None:
    # 所有者と閲覧者が違えば、どんなIDの組でも見えない。
    from server.modules.catalog.domain.tea import is_visible_to

    assume(owner_id != viewer_id)

    assert is_visible_to(owner_id, viewer_id) is False
