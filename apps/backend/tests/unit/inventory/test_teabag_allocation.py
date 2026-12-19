from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.brew_allocation import allocate_teabag_consumption
from server.modules.inventory.domain.brew_stock import BrewAllocation, BrewStock

FIRST = UUID(int=2)
SECOND = UUID(int=1)


@pytest.mark.parametrize(("required", "expected"), [(2, [2]), (3, [3]), (4, [3, 1])])
def test_allocate_at_first_lot_boundary(required, expected):
    # 最初の在庫の残量を超える場合だけ、次の在庫から消費する。
    lots = (BrewStock(lot_id=FIRST, remaining=3), BrewStock(lot_id=SECOND, remaining=2))

    assert allocate_teabag_consumption(lots, required) == [
        BrewAllocation(lot_id=lot.lot_id, consumed=quantity)
        for lot, quantity in zip(lots, expected, strict=False)
    ]


@given(first=st.integers(1, 100), second=st.integers(1, 100))
def test_exact_total_is_accepted_and_one_more_is_rejected(first, second):
    # 全在庫と同じ必要量は満たせるが、1個でも超えると割り当てられない。
    lots = (BrewStock(lot_id=FIRST, remaining=first), BrewStock(lot_id=SECOND, remaining=second))

    assert allocate_teabag_consumption(lots, first + second) == [
        BrewAllocation(lot_id=FIRST, consumed=first),
        BrewAllocation(lot_id=SECOND, consumed=second),
    ]
    with pytest.raises(ValueError, match="stock"):
        allocate_teabag_consumption(lots, first + second + 1)


def test_positive_requirement_cannot_be_allocated_without_lots():
    # 在庫が1件もなければ、最小の必要量でも割り当てられない。
    with pytest.raises(ValueError, match="stock"):
        allocate_teabag_consumption((), 1)


@pytest.mark.parametrize("required", [-1, 0])
def test_nonpositive_requirement_is_rejected(required):
    # 必要量は正でなければならない。
    with pytest.raises(ValueError, match="required"):
        allocate_teabag_consumption((BrewStock(lot_id=FIRST, remaining=1),), required)


def test_negative_remaining_stock_is_rejected():
    # 負の在庫残量は割り当ての入力として受け付けない。
    lots = (BrewStock(lot_id=FIRST, remaining=-1), BrewStock(lot_id=SECOND, remaining=2))

    with pytest.raises(ValueError, match="remaining"):
        allocate_teabag_consumption(lots, 1)
