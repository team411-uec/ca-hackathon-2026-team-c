from decimal import Decimal
from uuid import UUID

import pytest

from server.modules.inventory.domain.brew_allocation import allocate_leaf_consumption
from server.modules.inventory.domain.brew_stock import BrewAllocation, BrewStock

FIRST = UUID(int=2)
SECOND = UUID(int=1)


def test_allocate_fractional_leaf_consumption_skips_empty_lot():
    # 残量ゼロの在庫は飛ばし、小数の必要量を優先順の残りの在庫で満たす。
    empty = BrewStock(lot_id=UUID(int=3), remaining=Decimal("0"))
    first = BrewStock(lot_id=FIRST, remaining=Decimal("1.25"))
    second = BrewStock(lot_id=SECOND, remaining=Decimal("2.50"))

    assert allocate_leaf_consumption((empty, first, second), Decimal("3.00")) == [
        BrewAllocation(lot_id=FIRST, consumed=Decimal("1.25")),
        BrewAllocation(lot_id=SECOND, consumed=Decimal("1.75")),
    ]


def test_leaf_exact_total_is_accepted_and_fractional_shortfall_is_rejected():
    # 必要量を在庫から全量確保できる場合だけ割り当てる。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("1.25")),)

    assert allocate_leaf_consumption(lots, Decimal("1.25")) == [
        BrewAllocation(lot_id=FIRST, consumed=Decimal("1.25")),
    ]
    with pytest.raises(ValueError, match="stock"):
        allocate_leaf_consumption(lots, Decimal("1.26"))


def test_leaf_requirement_cannot_be_allocated_without_lots():
    # リーフの在庫が0件なら、正の必要量を割り当てられない。
    with pytest.raises(ValueError, match="stock"):
        allocate_leaf_consumption((), Decimal("0.01"))


@pytest.mark.parametrize(
    ("required", "expected"),
    [
        (Decimal("1.24"), [BrewAllocation(lot_id=FIRST, consumed=Decimal("1.24"))]),
        (Decimal("1.25"), [BrewAllocation(lot_id=FIRST, consumed=Decimal("1.25"))]),
        (
            Decimal("1.26"),
            [
                BrewAllocation(lot_id=FIRST, consumed=Decimal("1.25")),
                BrewAllocation(lot_id=SECOND, consumed=Decimal("0.01")),
            ],
        ),
    ],
)
def test_leaf_allocation_at_first_lot_boundary(required, expected):
    # 先頭の在庫を0.01 gでも超える場合だけ、2件目から消費する。
    lots = (
        BrewStock(lot_id=FIRST, remaining=Decimal("1.25")),
        BrewStock(lot_id=SECOND, remaining=Decimal("0.10")),
    )

    assert allocate_leaf_consumption(lots, required) == expected


@pytest.mark.parametrize("required", [Decimal("-0.01"), Decimal("0")])
def test_leaf_nonpositive_requirement_is_rejected(required):
    # リーフでも必要量は正でなければならない。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("1.25")),)

    with pytest.raises(ValueError, match="required"):
        allocate_leaf_consumption(lots, required)


def test_leaf_negative_remaining_stock_is_rejected():
    # リーフでも負の残量は割り当ての入力として受け付けない。
    lots = (BrewStock(lot_id=FIRST, remaining=Decimal("-0.01")),)

    with pytest.raises(ValueError, match="remaining"):
        allocate_leaf_consumption(lots, Decimal("0.01"))
