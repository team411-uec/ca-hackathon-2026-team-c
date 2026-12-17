from decimal import Decimal
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st
from server.modules.inventory.domain.brew_cancellation import restore_leaf_stock

from server.modules.inventory.domain.brew_stock import BrewAllocation, BrewStock

FIRST = UUID(int=1)
SECOND = UUID(int=2)
UNUSED = UUID(int=3)


def test_restore_consumption_to_the_original_lots():
    # 別々の在庫に消費量を戻し、取消対象外の在庫と入力順を維持する。
    lots = (
        BrewStock(lot_id=SECOND, remaining=Decimal("0.03")),
        BrewStock(lot_id=UNUSED, remaining=Decimal("0.04")),
        BrewStock(lot_id=FIRST, remaining=Decimal("0")),
    )
    allocations = (
        BrewAllocation(lot_id=FIRST, consumed=Decimal("0.01")),
        BrewAllocation(lot_id=SECOND, consumed=Decimal("0.02")),
    )

    assert restore_leaf_stock(lots, allocations) == [
        BrewStock(lot_id=SECOND, remaining=Decimal("0.05")),
        BrewStock(lot_id=UNUSED, remaining=Decimal("0.04")),
        BrewStock(lot_id=FIRST, remaining=Decimal("0.01")),
    ]


@given(
    remaining=st.decimals(min_value=0, max_value=100, places=2),
    consumed=st.decimals(min_value=Decimal("0.01"), max_value=100, places=2),
)
def test_restore_adds_recorded_consumption_to_current_stock(remaining, consumed):
    # 残量や消費量が変わっても、記録にある量だけを現在の残量に加える。
    lots = (BrewStock(lot_id=FIRST, remaining=remaining),)
    allocations = (BrewAllocation(lot_id=FIRST, consumed=consumed),)

    assert restore_leaf_stock(lots, allocations) == [
        BrewStock(lot_id=FIRST, remaining=remaining + consumed),
    ]


def test_no_recorded_consumption_is_rejected():
    # 在庫の有無にかかわらず、消費記録が空なら入力を拒否する。
    lot = BrewStock(lot_id=FIRST, remaining=Decimal("0.01"))

    with pytest.raises(ValueError, match="consumption"):
        restore_leaf_stock((lot,), ())
    with pytest.raises(ValueError, match="consumption"):
        restore_leaf_stock((), ())


def test_missing_original_lot_rejects_the_restore():
    # 戻し先が欠けている場合は、一部の在庫だけに戻さず入力を拒否する。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("0")),)
    allocations = (
        BrewAllocation(lot_id=FIRST, consumed=Decimal("0.01")),
        BrewAllocation(lot_id=SECOND, consumed=Decimal("0.01")),
    )

    with pytest.raises(ValueError, match="lot"):
        restore_leaf_stock(lots, allocations)


@pytest.mark.parametrize("consumed", [Decimal("-0.01"), Decimal("0")])
def test_nonpositive_recorded_consumption_is_rejected(consumed):
    # 記録の消費量が負またはゼロなら、その記録からは復元できない。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("0.01")),)
    allocations = (BrewAllocation(lot_id=FIRST, consumed=consumed),)

    with pytest.raises(ValueError, match="consumed"):
        restore_leaf_stock(lots, allocations)


def test_negative_current_stock_is_rejected():
    # 現在の残量が負なら、復元量を加算する前に拒否する。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("-0.01")),)
    allocations = (BrewAllocation(lot_id=FIRST, consumed=Decimal("0.02")),)

    with pytest.raises(ValueError, match="remaining"):
        restore_leaf_stock(lots, allocations)
