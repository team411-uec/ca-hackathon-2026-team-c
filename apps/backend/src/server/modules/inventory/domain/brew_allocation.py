"""必要な消費量を在庫の優先順に割り当てる。"""

from collections.abc import Sequence
from decimal import Decimal

from .brew_stock import BrewAllocation as BrewAllocation
from .brew_stock import BrewStock as BrewStock


def allocate_leaf_consumption(
    lots: Sequence[BrewStock[Decimal]], required: Decimal
) -> list[BrewAllocation[Decimal]]:
    """リーフの消費量をグラム単位で割り当てる。

    Parameters
    ----------
    lots : Sequence[BrewStock[Decimal]]
        消費優先順の在庫と残量（g）。
    required : Decimal
        必要な消費量（g）。

    Returns
    -------
    list[BrewAllocation[Decimal]]
        消費する在庫と消費量（g）。

    Raises
    ------
    ValueError
        必要量がゼロ以下、残量が負、量が有限でない、または在庫不足の場合。
    """
    if not required.is_finite():
        raise ValueError("required must be finite")
    if any(not lot.remaining.is_finite() for lot in lots):
        raise ValueError("remaining stock must be finite")

    return _allocate_consumption(lots, required)


def allocate_teabag_consumption(
    lots: Sequence[BrewStock[int]], required: int
) -> list[BrewAllocation[int]]:
    """ティーバッグの消費量を個数単位で割り当てる。

    Parameters
    ----------
    lots : Sequence[BrewStock[int]]
        消費優先順の在庫と残り個数。
    required : int
        必要な個数。

    Returns
    -------
    list[BrewAllocation[int]]
        消費する在庫と消費個数。

    Raises
    ------
    ValueError
        必要個数がゼロ以下、残り個数が負、または在庫不足の場合。
    """
    return _allocate_consumption(lots, required)


def _allocate_consumption[Amount: (int, Decimal)](
    lots: Sequence[BrewStock[Amount]], required: Amount
) -> list[BrewAllocation[Amount]]:
    """必要量を全量確保できる場合に、在庫別の消費量を返す。

    Parameters
    ----------
    lots : Sequence[BrewStock[Amount]]
        消費優先順の在庫と残量。
    required : Amount
        必要な消費量。

    Returns
    -------
    list[BrewAllocation[Amount]]
        消費する在庫と消費量。

    Raises
    ------
    ValueError
        必要量がゼロ以下、残量が負、または在庫不足の場合。
    """
    if required <= 0:
        raise ValueError("required must be greater than 0")
    if any(lot.remaining < 0 for lot in lots):
        raise ValueError("remaining stock must be nonnegative")

    allocations: list[BrewAllocation[Amount]] = []
    unallocated = required
    for lot in lots:
        if lot.remaining == 0:
            continue
        consumed = min(lot.remaining, unallocated)
        allocations.append(BrewAllocation(lot_id=lot.lot_id, consumed=consumed))
        unallocated -= consumed
        if unallocated == 0:
            return allocations

    raise ValueError("insufficient stock for the required amount")
