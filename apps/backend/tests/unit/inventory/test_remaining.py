"""在庫の残量計算のテスト。"""

from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain import calculate_remaining_grams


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
