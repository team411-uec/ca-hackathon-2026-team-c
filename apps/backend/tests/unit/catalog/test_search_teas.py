"""GET /teas?q= のユースケース（search_teas）のテスト。偽の repository を使う。

未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

import asyncio
from uuid import UUID

import pytest

from tests.fakes.catalog import FakeTeaRepository, LeakyTeaRepository, make_tea

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


def test_search_returns_shared_and_own_teas_but_not_others() -> None:
    # 共有の茶葉と自分専用の茶葉は検索に出て、他人の専用茶葉は出ない。
    from server.modules.catalog.application.search_teas import search_teas

    shared = make_tea(name="アールグレイ", owner_user_id=None)
    mine = make_tea(name="自家製アールグレイ", owner_user_id=ME)
    others = make_tea(name="他人のアールグレイ", owner_user_id=OTHER)
    repository = FakeTeaRepository([shared, mine, others])

    found = asyncio.run(search_teas(ME, "アールグレイ", teas=repository))

    assert {tea.id for tea in found} == {shared.id, mine.id}


def test_search_passes_authenticated_user_as_viewer() -> None:
    # 見える範囲を絞るため、認証済みユーザーのIDを閲覧者として repository に渡す。
    from server.modules.catalog.application.search_teas import search_teas

    repository = FakeTeaRepository()

    asyncio.run(search_teas(ME, "ダージリン", teas=repository))

    assert repository.search_calls == [(ME, "ダージリン")]


def test_search_strips_surrounding_whitespace_from_query() -> None:
    # 前後の空白（全角を含む）を取り除いてから検索する。
    from server.modules.catalog.application.search_teas import search_teas

    repository = FakeTeaRepository()

    asyncio.run(search_teas(ME, " 　アッサム　 ", teas=repository))

    assert repository.search_calls == [(ME, "アッサム")]


@pytest.mark.parametrize("query", [None, "", "   ", "　"])
def test_search_without_query_lists_all_visible_teas(query: str | None) -> None:
    # 検索語がない・空白だけのときは、絞り込まずに見える茶葉をすべて返す。
    from server.modules.catalog.application.search_teas import search_teas

    shared = make_tea(name="セイロン", owner_user_id=None)
    mine = make_tea(name="マイブレンド", owner_user_id=ME)
    others = make_tea(name="ヒミツブレンド", owner_user_id=OTHER)
    repository = FakeTeaRepository([shared, mine, others])

    found = asyncio.run(search_teas(ME, query, teas=repository))

    assert repository.search_calls == [(ME, None)]
    assert {tea.id for tea in found} == {shared.id, mine.id}


def test_search_drops_others_private_teas_even_if_repository_leaks_them() -> None:
    # repository が誤って他人の専用茶葉を返しても、ユースケースが取り除く（完了条件の二重の守り）。
    from server.modules.catalog.application.search_teas import search_teas

    shared = make_tea(name="ニルギリ", owner_user_id=None)
    mine = make_tea(name="ニルギリ（自分用）", owner_user_id=ME)
    others = make_tea(name="ニルギリ（他人）", owner_user_id=OTHER)
    repository = LeakyTeaRepository([shared, mine, others])

    found = asyncio.run(search_teas(ME, "ニルギリ", teas=repository))

    assert {tea.id for tea in found} == {shared.id, mine.id}


def test_search_keeps_repository_order() -> None:
    # 並び順は repository が決めたものをそのまま返す（ユースケースは並べ替えない）。
    from server.modules.catalog.application.search_teas import search_teas

    teas = [
        make_tea(name="C ブレンド", owner_user_id=None),
        make_tea(name="A ブレンド", owner_user_id=ME),
        make_tea(name="B ブレンド", owner_user_id=None),
    ]
    repository = FakeTeaRepository(teas)

    found = asyncio.run(search_teas(ME, "ブレンド", teas=repository))

    assert [tea.name for tea in found] == ["A ブレンド", "B ブレンド", "C ブレンド"]
