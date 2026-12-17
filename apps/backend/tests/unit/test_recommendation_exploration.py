"""類似度上位以外から外れ枠を選ぶ処理を検証する。"""

from typing import cast
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain.candidates import select_exploration_candidate


# 類似度上位を除き、残りのうち総合順位が最も高い茶葉を1件返す。
def test_exploration_candidate_is_highest_ranked_outside_similarity_leaders():
    first, second, third, fourth = (UUID(int=value) for value in range(1, 5))

    selected = select_exploration_candidate(
        ranked_candidate_ids=[first, second, third, fourth],
        high_similarity_ids={first, second},
    )

    assert selected == third


# 候補が空の場合や、選べる候補がゼロまたは1件の場合の戻り値を確認する。
@pytest.mark.parametrize(
    ("ranked_candidate_ids", "high_similarity_ids", "expected"),
    [
        pytest.param([], set(), None, id="候補が空"),
        pytest.param([UUID(int=1)], {UUID(int=1)}, None, id="候補がすべて類似度上位"),
        pytest.param(
            [UUID(int=2), UUID(int=1)], set(), UUID(int=2), id="類似度上位に該当する候補がない"
        ),
        pytest.param(
            [UUID(int=1), UUID(int=2), UUID(int=3)],
            {UUID(int=1), UUID(int=2)},
            UUID(int=3),
            id="末尾の候補だけが選べる",
        ),
        pytest.param(
            [UUID(int=1)],
            {UUID(int=2)},
            UUID(int=1),
            id="類似度上位のIDが候補リストに含まれない",
        ),
    ],
)
def test_exploration_candidate_boundaries(
    ranked_candidate_ids: list[UUID], high_similarity_ids: set[UUID], expected: UUID | None
):
    assert select_exploration_candidate(ranked_candidate_ids, high_similarity_ids) == expected


# 引数のコンテナまたは要素の型が違う場合は、問題の引数名を含む型エラーにする。
@pytest.mark.parametrize(
    ("argument", "input_value"),
    [
        pytest.param("ranked_candidate_ids", None, id="候補リストが欠けている"),
        pytest.param("ranked_candidate_ids", {UUID(int=1)}, id="候補がリストではなく集合"),
        pytest.param(
            "ranked_candidate_ids",
            [UUID(int=1), str(UUID(int=2))],
            id="候補リストに文字列のIDが混ざっている",
        ),
        pytest.param("high_similarity_ids", None, id="類似度上位の集合が欠けている"),
        pytest.param("high_similarity_ids", [UUID(int=1)], id="類似度上位が集合ではなくリスト"),
        pytest.param(
            "high_similarity_ids",
            {UUID(int=1), str(UUID(int=2))},
            id="類似度上位の集合に文字列のIDが混ざっている",
        ),
    ],
)
def test_exploration_candidate_rejects_incorrect_input_types(argument: str, input_value: object):
    ranked_candidate_ids = [UUID(int=1)]
    high_similarity_ids: set[UUID] = set()
    # 型の条件に違反する値を、実行時検証まで意図的に渡す。
    if argument == "ranked_candidate_ids":
        ranked_candidate_ids = cast("list[UUID]", input_value)
    else:
        high_similarity_ids = cast("set[UUID]", input_value)

    with pytest.raises(TypeError, match=argument):
        select_exploration_candidate(ranked_candidate_ids, high_similarity_ids)


# 類似度上位に該当する候補の位置を変えても、最初に該当しない候補を選ぶ。
@given(is_high_similarity=st.lists(st.booleans()))
def test_exploration_candidate_uses_first_eligible_position(is_high_similarity: list[bool]):
    ranked_candidate_ids = [UUID(int=position) for position in range(len(is_high_similarity))]
    high_similarity_ids = {
        tea_id
        for tea_id, is_high in zip(ranked_candidate_ids, is_high_similarity, strict=True)
        if is_high
    }
    expected = (
        ranked_candidate_ids[is_high_similarity.index(False)]
        if False in is_high_similarity
        else None
    )

    assert select_exploration_candidate(ranked_candidate_ids, high_similarity_ids) == expected
