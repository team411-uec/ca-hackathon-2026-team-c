from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.brew_consumption import calculate_leaf_consumption


def test_leaf_consumption_preserves_fractional_grams():
    # 1杯2.35 gのリーフを3杯淹れると、小数を保ったまま7.05 gを消費する。
    consumed = calculate_leaf_consumption(cups=3, grams_per_cup=Decimal("2.35"))

    assert isinstance(consumed, Decimal)
    assert consumed == Decimal("7.05")


@given(
    cups=st.integers(min_value=1, max_value=100),
    grams_per_cup=st.decimals(min_value=Decimal("0.001"), max_value=100, places=3),
)
def test_leaf_consumption_adds_one_serving_for_each_additional_cup(cups, grams_per_cup):
    # リーフは1杯分の使用量から始まり、杯数を1増やすごとに同じ量を追加で消費する。
    assert calculate_leaf_consumption(1, grams_per_cup) == grams_per_cup
    consumed = calculate_leaf_consumption(cups, grams_per_cup)
    consumed_with_extra_cup = calculate_leaf_consumption(cups + 1, grams_per_cup)

    assert consumed_with_extra_cup - consumed == grams_per_cup


@pytest.mark.parametrize("cups", [0, -1])
def test_leaf_rejects_nonpositive_cups(cups):
    # リーフは1杯未満の記録を受け付けない。
    with pytest.raises(ValueError, match="cups"):
        calculate_leaf_consumption(cups=cups, grams_per_cup=Decimal("2"))


@pytest.mark.parametrize("grams_per_cup", [Decimal("0"), Decimal("-0.01")])
def test_leaf_requires_positive_grams_per_cup(grams_per_cup):
    # リーフの1杯分の使用量がゼロか負数なら消費量を計算できない。
    with pytest.raises(ValueError, match="grams_per_cup"):
        calculate_leaf_consumption(cups=1, grams_per_cup=grams_per_cup)
