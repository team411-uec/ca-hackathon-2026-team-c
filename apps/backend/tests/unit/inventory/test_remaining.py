"""在庫の残量計算のテスト。"""

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain import (
    calculate_remaining_cups,
    calculate_remaining_grams,
)


# 全体量50 gのリーフが60%残っているとき、残量は30 gになる。
def test_calculate_remaining_grams() -> None:
    remaining_grams = calculate_remaining_grams(Decimal("50"), Decimal("0.60"))

    assert remaining_grams == Decimal("30")


# 生成した全体量と残りの割合から、期待どおりの残量を g で求められる。
@given(
    total_grams=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    percent=st.integers(min_value=0, max_value=100),
)
def test_calculate_remaining_grams_for_generated_inputs(total_grams: Decimal, percent: int) -> None:
    remaining_grams = calculate_remaining_grams(total_grams, Decimal(percent) / 100)

    assert remaining_grams * 100 == total_grams * percent


# リーフが30 g残っていて、1杯に3 g使うとき、残りは10杯になる。
def test_calculate_remaining_cups() -> None:
    remaining_cups = calculate_remaining_cups(Decimal("30"), Decimal("3"))

    assert type(remaining_cups) is int
    assert remaining_cups == 10


# リーフが10 g残っていて、1杯に3 g使うとき、端数を切り捨てて3杯になる。
def test_calculate_remaining_cups_discards_fraction() -> None:
    remaining_cups = calculate_remaining_cups(Decimal("10"), Decimal("3"))

    assert type(remaining_cups) is int
    assert remaining_cups == 3


# 生成した杯数と1杯分の使用量から作った残量を換算すると、元の杯数に戻る。
@given(
    expected_cups=st.integers(min_value=0, max_value=1000),
    grams_per_cup=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("20"), places=2),
)
def test_calculate_remaining_cups_for_generated_inputs(
    expected_cups: int, grams_per_cup: Decimal
) -> None:
    remaining_grams = expected_cups * grams_per_cup
    remaining_cups = calculate_remaining_cups(remaining_grams, grams_per_cup)

    assert type(remaining_cups) is int
    assert remaining_cups == expected_cups


# 負の残量とゼロ以下の使用量について、それぞれの入力エラーの理由を確認する。
@pytest.mark.parametrize(
    ("remaining_grams", "grams_per_cup", "error_match"),
    [
        pytest.param(Decimal("-1"), Decimal("3"), r"残量.*非負数", id="negative-remaining-grams"),
        pytest.param(Decimal("30"), Decimal("0"), r"1杯分の使用量.*正数", id="zero-grams-per-cup"),
        pytest.param(
            Decimal("30"), Decimal("-3"), r"1杯分の使用量.*正数", id="negative-grams-per-cup"
        ),
    ],
)
def test_calculate_remaining_cups_rejects_invalid_inputs(
    remaining_grams: Decimal, grams_per_cup: Decimal, error_match: str
) -> None:
    with pytest.raises(ValueError, match=error_match):
        calculate_remaining_cups(remaining_grams, grams_per_cup)


# 残りの割合が0%なら0 g、100%なら全体量を返す。
@pytest.mark.parametrize(
    ("ratio", "expected_grams"),
    [(Decimal("0"), Decimal("0")), (Decimal("1"), Decimal("50"))],
)
def test_calculate_remaining_grams_at_ratio_boundaries(
    ratio: Decimal, expected_grams: Decimal
) -> None:
    assert calculate_remaining_grams(Decimal("50"), ratio) == expected_grams


# 残りの割合が0%未満または100%超なら、割合の範囲を示す入力エラーになる。
@pytest.mark.parametrize("ratio", [Decimal("-0.01"), Decimal("1.01")])
def test_calculate_remaining_grams_rejects_out_of_range_ratio(ratio: Decimal) -> None:
    with pytest.raises(ValueError, match=r"割合.*0以上1以下"):
        calculate_remaining_grams(Decimal("50"), ratio)


# リーフの残量が0 gなら、残り杯数は整数の0杯になる。
def test_calculate_remaining_cups_with_zero_grams() -> None:
    remaining_cups = calculate_remaining_cups(Decimal("0"), Decimal("3"))

    assert type(remaining_cups) is int
    assert remaining_cups == 0
