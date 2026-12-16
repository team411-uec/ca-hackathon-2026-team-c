"""在庫の残量計算のテスト。"""

from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain import (
    calculate_remaining_cups,
    calculate_remaining_grams,
    validate_remaining_count,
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


# 残量が負、または1杯分の使用量が0 g以下なら入力エラーになる。
@pytest.mark.parametrize(
    ("remaining_grams", "grams_per_cup"),
    [
        pytest.param(Decimal("-1"), Decimal("3"), id="negative-remaining-grams"),
        pytest.param(Decimal("30"), Decimal("0"), id="zero-grams-per-cup"),
        pytest.param(Decimal("30"), Decimal("-3"), id="negative-grams-per-cup"),
    ],
)
def test_calculate_remaining_cups_rejects_invalid_inputs(
    remaining_grams: Decimal, grams_per_cup: Decimal
) -> None:
    with pytest.raises(ValueError):  # noqa: PT011 - エラー文言は仕様に含まれない。
        calculate_remaining_cups(remaining_grams, grams_per_cup)


# 残り7杯を指定すると、整数の7を返す。
def test_validate_remaining_count() -> None:
    remaining_count = validate_remaining_count(7)

    assert type(remaining_count) is int
    assert remaining_count == 7


# 負の残り杯数を指定すると、残り杯数は0以上と伝える入力エラーになる。
def test_validate_remaining_count_rejects_negative_count() -> None:
    with pytest.raises(ValueError, match=r"残り杯数.*0以上"):
        validate_remaining_count(-1)


# 生成した0以上の残り杯数は、整数のまま返る。
@given(count=st.integers(min_value=0))
def test_validate_remaining_count_for_generated_inputs(count: int) -> None:
    remaining_count = validate_remaining_count(count)

    assert type(remaining_count) is int
    assert remaining_count == count
