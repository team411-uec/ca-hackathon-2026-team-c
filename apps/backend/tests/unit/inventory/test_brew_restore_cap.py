"""取り消しで戻した残量を、在庫の全体量で頭打ちにする純粋な関数のテスト（#39）。

淹れたあとにスライダーで残量を直していると、取り消しで戻した量が全体量を超えることがある
（DB の制約 remaining <= total に反する）。全体量を超える分は戻さない。

予定のシグネチャ（server.modules.inventory.domain.brew_cancellation）::

    def cap_stock_at_total[Amount: (int, Decimal)](
        lots: Sequence[BrewStock[Amount]], totals: Mapping[UUID, Amount]
    ) -> list[BrewStock[Amount]]

まだない関数なので、各テストの中で import する（収集エラーでほかのテストまで止めないため）。
"""

from decimal import Decimal
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.brew_stock import BrewAllocation, BrewStock

FIRST = UUID(int=1)
SECOND = UUID(int=2)


def test_cap_keeps_teabag_counts_at_or_below_total():
    # 全体量を超えた在庫だけを全体量にし、超えていない在庫はそのまま。順番は入力のまま。
    from server.modules.inventory.domain.brew_cancellation import cap_stock_at_total

    lots = [BrewStock(lot_id=FIRST, remaining=12), BrewStock(lot_id=SECOND, remaining=7)]

    assert cap_stock_at_total(lots, {FIRST: 10, SECOND: 10}) == [
        BrewStock(lot_id=FIRST, remaining=10),
        BrewStock(lot_id=SECOND, remaining=7),
    ]


def test_cap_leaf_grams_at_boundary():
    # 全体量ちょうどはそのまま、0.01g でも超えたら全体量に戻す（境界の前後）。
    from server.modules.inventory.domain.brew_cancellation import cap_stock_at_total

    totals = {FIRST: Decimal("50"), SECOND: Decimal("50")}
    lots = [
        BrewStock(lot_id=FIRST, remaining=Decimal("50")),
        BrewStock(lot_id=SECOND, remaining=Decimal("50.01")),
    ]

    assert cap_stock_at_total(lots, totals) == [
        BrewStock(lot_id=FIRST, remaining=Decimal("50")),
        BrewStock(lot_id=SECOND, remaining=Decimal("50")),
    ]
    assert cap_stock_at_total([BrewStock(lot_id=FIRST, remaining=Decimal("49.99"))], totals) == [
        BrewStock(lot_id=FIRST, remaining=Decimal("49.99"))
    ]


def test_cap_rejects_lot_without_total():
    # 全体量が分からない在庫があれば、頭打ちにできないので ValueError。
    from server.modules.inventory.domain.brew_cancellation import cap_stock_at_total

    with pytest.raises(ValueError, match="total"):
        cap_stock_at_total([BrewStock(lot_id=FIRST, remaining=3)], {SECOND: 10})


@given(
    remaining=st.integers(min_value=0, max_value=100),
    consumed=st.integers(min_value=1, max_value=100),
    total=st.integers(min_value=1, max_value=100),
)
def test_restore_then_cap_never_exceeds_total_and_restores_when_room(
    remaining: int, consumed: int, total: int
):
    # 性質：戻して頭打ちにした残量は、いつも min(戻す前の残量 + 減らした量, 全体量)。
    # つまり全体量を超えず、全体量に余裕があれば減らした量をそのまま戻す。
    from server.modules.inventory.domain.brew_cancellation import (
        cap_stock_at_total,
        restore_teabag_stock,
    )

    remaining = min(remaining, total)
    restored = restore_teabag_stock(
        [BrewStock(lot_id=FIRST, remaining=remaining)],
        [BrewAllocation(lot_id=FIRST, consumed=consumed)],
    )

    [capped] = cap_stock_at_total(restored, {FIRST: total})

    assert capped.remaining == min(remaining + consumed, total)
    assert capped.remaining <= total


@given(
    remaining=st.decimals(min_value=0, max_value=1000, places=2),
    consumed=st.decimals(min_value=Decimal("0.01"), max_value=1000, places=2),
    total=st.decimals(min_value=Decimal("0.01"), max_value=1000, places=2),
)
def test_leaf_restore_then_cap_never_exceeds_total(
    remaining: Decimal, consumed: Decimal, total: Decimal
):
    # 性質：リーフ（g、小数）でも、戻して頭打ちにした残量は min(戻す前 + 減らした量, 全体量)。
    from server.modules.inventory.domain.brew_cancellation import (
        cap_stock_at_total,
        restore_leaf_stock,
    )

    remaining = min(remaining, total)
    restored = restore_leaf_stock(
        [BrewStock(lot_id=FIRST, remaining=remaining)],
        [BrewAllocation(lot_id=FIRST, consumed=consumed)],
    )

    [capped] = cap_stock_at_total(restored, {FIRST: total})

    assert capped.remaining == min(remaining + consumed, total)
