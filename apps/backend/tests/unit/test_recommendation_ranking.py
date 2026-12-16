"""特徴量の平均による茶葉の順位付けを検証する。"""

from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain.candidates import (
    CandidateFeatures,
    rank_candidates_by_score,
)


# 各項目で範囲外の値、NaN、正負の無限大を受け取ると ValueError になることを確認する。
@pytest.mark.parametrize(
    ("field", "rejected_value"),
    [
        pytest.param("similarity", -1.01, id="類似度が下限の-1を下回る"),
        pytest.param("similarity", 1.01, id="類似度が上限の1を超える"),
        pytest.param("preference_match", -0.01, id="好みとの一致率が下限の0を下回る"),
        pytest.param("preference_match", 1.01, id="好みとの一致率が上限の1を超える"),
        pytest.param("rating_influence", -1.01, id="星評価の影響が下限の-1を下回る"),
        pytest.param("rating_influence", 1.01, id="星評価の影響が上限の1を超える"),
        *[
            pytest.param(field, value, id=f"{field_label}が{value_label}")
            for field, field_label in (
                ("similarity", "類似度"),
                ("preference_match", "好みとの一致率"),
                ("rating_influence", "星評価の影響"),
            )
            for value, value_label in (
                (float("nan"), "数値でない（NaN）"),
                (float("inf"), "正の無限大"),
                (float("-inf"), "負の無限大"),
            )
        ],
    ],
)
def test_candidate_features_reject_out_of_range_or_non_finite_values(
    field: str, rejected_value: float
):
    with pytest.raises(ValueError, match=field):
        CandidateFeatures(
            tea_id=UUID(int=1),
            similarity=rejected_value if field == "similarity" else 0.5,
            preference_match=rejected_value if field == "preference_match" else 0.5,
            rating_influence=rejected_value if field == "rating_influence" else 0.0,
        )


# 範囲の上下限と、好み・星評価の欠損を有効な入力として受け入れることを確認する。
@pytest.mark.parametrize(
    ("similarity", "preference_match", "rating_influence"),
    [(-1.0, 0.0, -1.0), (1.0, 1.0, 1.0), (0.0, None, None)],
)
def test_candidate_features_accept_boundaries_and_optional_missing_values(
    similarity: float, preference_match: float | None, rating_influence: float | None
):
    tea_id = UUID(int=1)
    candidate = CandidateFeatures(
        tea_id=tea_id,
        similarity=similarity,
        preference_match=preference_match,
        rating_influence=rating_influence,
    )

    assert rank_candidates_by_score([candidate]) == [tea_id]


# 正規化によって順位が逆転する2候補を使い、正規化後の平均で順位が決まることを確認する。
def test_rank_candidates_by_mean_of_normalized_features():
    lower = UUID(int=1)
    higher = UUID(int=2)
    candidates = [
        CandidateFeatures(tea_id=lower, similarity=0.5, preference_match=0.0, rating_influence=0.5),
        CandidateFeatures(
            tea_id=higher, similarity=0.2, preference_match=0.9, rating_influence=-0.2
        ),
    ]

    assert rank_candidates_by_score(candidates) == [higher, lower]


# 欠損は平均から除き、実際に入力された 0.0 は平均に含めることを確認する。
@pytest.mark.parametrize(
    ("preference_match", "rating_influence", "ranks_first"),
    [
        (None, 0.4, True),
        (0.7, None, True),
        (None, None, True),
        (0.0, None, False),
        (None, 0.0, False),
    ],
)
def test_rank_candidates_averages_only_available_features(
    preference_match: float | None, rating_influence: float | None, ranks_first: bool
):
    candidate = UUID(int=1)
    reference = UUID(int=2)
    candidates = [
        CandidateFeatures(
            tea_id=reference, similarity=0.4, preference_match=None, rating_influence=None
        ),
        CandidateFeatures(
            tea_id=candidate,
            similarity=0.6,
            preference_match=preference_match,
            rating_influence=rating_influence,
        ),
    ]
    expected = [candidate, reference] if ranks_first else [reference, candidate]

    assert rank_candidates_by_score(candidates) == expected


# 類似度と同じ正規化値を持つ特徴量を平均に加えても、候補の順位が変わらないことを確認する。
@given(
    steps=st.lists(st.integers(min_value=0, max_value=8), min_size=2, max_size=2, unique=True),
    include_preference=st.booleans(),
    include_rating=st.booleans(),
)
def test_optional_features_equal_to_similarity_preserve_ranking(
    steps: list[int], include_preference: bool, include_rating: bool
):
    lower, higher = sorted(steps)
    candidates = [
        CandidateFeatures(
            tea_id=UUID(int=lower),
            similarity=lower / 4 - 1,
            preference_match=None,
            rating_influence=None,
        ),
        CandidateFeatures(
            tea_id=UUID(int=higher),
            similarity=higher / 4 - 1,
            preference_match=higher / 8 if include_preference else None,
            rating_influence=higher / 4 - 1 if include_rating else None,
        ),
    ]

    assert rank_candidates_by_score(candidates) == [UUID(int=higher), UUID(int=lower)]
