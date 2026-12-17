"""過去の星評価が茶葉候補のスコアに与える影響を検証する。"""

from math import nextafter
from typing import cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain.features import calculate_rating_influence
from server.modules.recommendation.domain.models import RatedTeaSimilarity


# 星評価の範囲外は ValueError、整数以外は TypeError で拒否する。
@pytest.mark.parametrize(
    ("rating", "expected_error"),
    [
        pytest.param(0, ValueError, id="星評価が下限の1を下回る"),
        pytest.param(4, ValueError, id="星評価が上限の3を超える"),
        pytest.param(1.5, TypeError, id="星評価が小数"),
        pytest.param("3", TypeError, id="星評価が文字列"),
        pytest.param(True, TypeError, id="星評価が真偽値"),
        pytest.param(None, TypeError, id="必須の星評価が欠けている"),
    ],
)
def test_rated_tea_similarity_rejects_unsupported_ratings(
    rating: object, expected_error: type[Exception]
):
    with pytest.raises(expected_error, match="rating"):
        RatedTeaSimilarity(rating=cast(int, rating), similarity=0.5)


# 類似度では境界のすぐ外側と非有限値を拒否し、数値以外は型エラーにする。
@pytest.mark.parametrize(
    ("similarity", "expected_error"),
    [
        pytest.param(nextafter(-1.0, -2.0), ValueError, id="類似度が下限の-1を下回る"),
        pytest.param(nextafter(1.0, 2.0), ValueError, id="類似度が上限の1を超える"),
        pytest.param(float("nan"), ValueError, id="類似度がNaN"),
        pytest.param(float("inf"), ValueError, id="類似度が正の無限大"),
        pytest.param(float("-inf"), ValueError, id="類似度が負の無限大"),
        pytest.param("0.5", TypeError, id="類似度が文字列"),
        pytest.param(True, TypeError, id="類似度が真偽値"),
        pytest.param(None, TypeError, id="必須の類似度が欠けている"),
    ],
)
def test_rated_tea_similarity_rejects_unsupported_similarity(
    similarity: object, expected_error: type[Exception]
):
    with pytest.raises(expected_error, match="similarity"):
        RatedTeaSimilarity(rating=3, similarity=cast(float, similarity))


# 星3と星1は類似度に応じて加点・減点し、星2と負の類似度の寄与はゼロになる。
@pytest.mark.parametrize(
    ("rating", "similarity", "expected"),
    [
        pytest.param(3, 1.0, 1.0, id="高評価で類似度が最大"),
        pytest.param(1, 1.0, -1.0, id="低評価で類似度が最大"),
        pytest.param(2, 1.0, 0.0, id="星2は中立"),
        pytest.param(3, 0.0, 0.0, id="類似度がゼロ"),
        pytest.param(3, -1.0, 0.0, id="高評価でも負の類似度は加点しない"),
        pytest.param(1, -1.0, 0.0, id="低評価でも負の類似度は減点しない"),
    ],
)
def test_rating_influence_for_one_rated_tea(rating: int, similarity: float, expected: float):
    rated_similarities = [RatedTeaSimilarity(rating=rating, similarity=similarity)]

    assert calculate_rating_influence(rated_similarities) == pytest.approx(expected)


# 星2も評価件数に含め、各茶葉の寄与の平均を返す。
def test_rating_influence_averages_contributions_including_neutral_ratings():
    rated_similarities = [
        RatedTeaSimilarity(rating=3, similarity=0.8),
        RatedTeaSimilarity(rating=1, similarity=0.4),
        RatedTeaSimilarity(rating=2, similarity=1.0),
    ]

    assert calculate_rating_influence(rated_similarities) == pytest.approx((0.8 - 0.4) / 3)


# 評価履歴が空なら、評価の影響が未計算であることを None で表す。
def test_rating_influence_is_missing_without_ratings():
    assert calculate_rating_influence([]) is None


# 同じ類似度の星3と星1を組み合わせると、加点と減点が打ち消し合う。
@given(similarity=st.floats(min_value=0.0, max_value=1.0))
def test_equally_similar_high_and_low_ratings_cancel_out(similarity: float):
    rated_similarities = [
        RatedTeaSimilarity(rating=3, similarity=similarity),
        RatedTeaSimilarity(rating=1, similarity=similarity),
    ]

    assert calculate_rating_influence(rated_similarities) == 0.0
