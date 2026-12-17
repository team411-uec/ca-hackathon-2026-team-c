"""在庫外の茶葉の順位付けと外れ枠を組み合わせて検証する。"""

from typing import cast
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain.candidates import recommend_new_teas
from server.modules.recommendation.domain.models import CandidateFeatures


# 候補・在庫 ID・件数に型違いがあれば、問題の引数名を含む型エラーを返す。
@pytest.mark.parametrize(
    ("argument", "input_value"),
    [
        pytest.param("candidates", None, id="候補リストが欠けている"),
        pytest.param("candidates", (), id="候補がリストではなくタプル"),
        pytest.param("candidates", [UUID(int=1)], id="候補に特徴量ではなくIDが入っている"),
        pytest.param("owned_tea_ids", None, id="在庫IDの集合が欠けている"),
        pytest.param("owned_tea_ids", [UUID(int=1)], id="在庫IDが集合ではなくリスト"),
        pytest.param("owned_tea_ids", {str(UUID(int=1))}, id="在庫IDがUUIDではなく文字列"),
        pytest.param("limit", 1.5, id="推薦件数の上限が小数"),
        pytest.param("limit", True, id="推薦件数の上限が真偽値"),
        pytest.param("similarity_top_count", "1", id="類似度上位の件数が文字列"),
        pytest.param("similarity_top_count", True, id="類似度上位の件数が真偽値"),
    ],
)
def test_recommend_new_teas_rejects_incorrect_input_types(argument: str, input_value: object):
    # 型の条件に違反する値を、実行時検証まで意図的に渡す。
    inputs: dict[str, object] = {
        "candidates": [],
        "owned_tea_ids": set(),
        "limit": 1,
        "similarity_top_count": 1,
    }
    inputs[argument] = input_value

    with pytest.raises(TypeError, match=argument):
        recommend_new_teas(
            cast("list[CandidateFeatures]", inputs["candidates"]),
            cast("set[UUID]", inputs["owned_tea_ids"]),
            limit=cast(int, inputs["limit"]),
            similarity_top_count=cast(int, inputs["similarity_top_count"]),
        )


# 推薦件数の上限と類似度上位の件数は、どちらも1以上の整数に限る。
@pytest.mark.parametrize(
    ("limit", "similarity_top_count", "argument"),
    [
        pytest.param(-1, 1, "limit", id="推薦件数の上限が負"),
        pytest.param(0, 1, "limit", id="推薦件数の上限がゼロ"),
        pytest.param(1, 0, "similarity_top_count", id="類似度上位の件数がゼロ"),
        pytest.param(1, -1, "similarity_top_count", id="類似度上位の件数が負"),
    ],
)
def test_recommend_new_teas_rejects_out_of_range_counts(
    limit: int, similarity_top_count: int, argument: str
):
    with pytest.raises(ValueError, match=argument):
        recommend_new_teas([], set(), limit=limit, similarity_top_count=similarity_top_count)


# 推薦可能な候補が0件または1件でも、返せる候補だけを返す。
@pytest.mark.parametrize(
    ("candidate_ids", "owned_tea_ids", "expected_ids"),
    [
        pytest.param([], set(), [], id="候補が空"),
        pytest.param([UUID(int=1)], {UUID(int=1)}, [], id="全候補が手持ち"),
        pytest.param([UUID(int=1)], set(), [UUID(int=1)], id="候補が1件だけ"),
    ],
)
def test_recommend_new_teas_handles_few_eligible_candidates(
    candidate_ids: list[UUID], owned_tea_ids: set[UUID], expected_ids: list[UUID]
):
    candidates = [
        CandidateFeatures(
            tea_id=tea_id, similarity=0.5, preference_match=None, rating_influence=None
        )
        for tea_id in candidate_ids
    ]

    result = recommend_new_teas(candidates, owned_tea_ids, limit=1, similarity_top_count=1)

    assert result == expected_ids


# 手持ちを除いた後に類似度上位を決め、通常枠と外れ枠を総合スコアで選ぶ。
def test_recommend_new_teas_filters_owned_tea_and_reserves_exploration_slot():
    owned, usual, runner_up, exploratory, other = (UUID(int=value) for value in range(1, 6))
    candidates = [
        CandidateFeatures(
            tea_id=exploratory, similarity=0.3, preference_match=1.0, rating_influence=0.6
        ),
        CandidateFeatures(tea_id=owned, similarity=1.0, preference_match=1.0, rating_influence=1.0),
        CandidateFeatures(
            tea_id=runner_up, similarity=0.9, preference_match=0.8, rating_influence=0.6
        ),
        CandidateFeatures(
            tea_id=other, similarity=0.5, preference_match=0.0, rating_influence=-1.0
        ),
        CandidateFeatures(tea_id=usual, similarity=0.8, preference_match=1.0, rating_influence=1.0),
    ]

    assert recommend_new_teas(candidates, {owned}, limit=2, similarity_top_count=2) == [
        usual,
        exploratory,
    ]


# 外れ枠の候補がなければ、総合順位順に上限まで返す。
@pytest.mark.parametrize(
    ("limit", "expected_ids"),
    [
        pytest.param(3, [UUID(int=2), UUID(int=1)], id="外れ枠なしで候補数が上限未満"),
        pytest.param(1, [UUID(int=2)], id="推薦件数の上限が1"),
    ],
)
def test_recommend_new_teas_fills_available_slots_without_exploration(
    limit: int, expected_ids: list[UUID]
):
    candidates = [
        CandidateFeatures(
            tea_id=UUID(int=1), similarity=0.2, preference_match=None, rating_influence=None
        ),
        CandidateFeatures(
            tea_id=UUID(int=2), similarity=0.8, preference_match=None, rating_influence=None
        ),
    ]

    assert (
        recommend_new_teas(candidates, set(), limit=limit, similarity_top_count=2) == expected_ids
    )


# 候補や上限件数が変わっても、在庫外の候補を重複なく上限まで返す。
@given(
    is_owned=st.lists(st.booleans(), max_size=12),
    limit=st.integers(min_value=1, max_value=12),
    similarity_top_count=st.integers(min_value=1, max_value=12),
)
def test_recommend_new_teas_returns_only_distinct_unowned_candidates(
    is_owned: list[bool], limit: int, similarity_top_count: int
):
    candidates = [
        CandidateFeatures(
            tea_id=UUID(int=index),
            similarity=index / 12,
            preference_match=None,
            rating_influence=None,
        )
        for index in range(len(is_owned))
    ]
    owned_tea_ids = {UUID(int=index) for index, owned in enumerate(is_owned) if owned}
    eligible_tea_ids = {candidate.tea_id for candidate in candidates} - owned_tea_ids

    result = recommend_new_teas(
        candidates, owned_tea_ids, limit=limit, similarity_top_count=similarity_top_count
    )

    assert len(result) == len(set(result)) == min(limit, len(eligible_tea_ids))
    assert set(result) <= eligible_tea_ids
