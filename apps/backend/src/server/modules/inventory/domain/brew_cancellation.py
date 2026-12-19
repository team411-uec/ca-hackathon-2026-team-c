"""淹れた記録の消費量を元の在庫へ戻す。"""

from collections.abc import Mapping, Sequence
from decimal import Decimal
from uuid import UUID

from .brew_stock import BrewAllocation, BrewStock


def restore_leaf_stock(
    lots: Sequence[BrewStock[Decimal]], allocations: Sequence[BrewAllocation[Decimal]]
) -> list[BrewStock[Decimal]]:
    """取り消したリーフの消費量をグラム単位で在庫に戻す。

    Parameters
    ----------
    lots : Sequence[BrewStock[Decimal]]
        現在の在庫と残量（g）。
    allocations : Sequence[BrewAllocation[Decimal]]
        取り消す記録の在庫別の消費量（g）。

    Returns
    -------
    list[BrewStock[Decimal]]
        復元後の在庫と残量（g）。順序は入力と同じ。

    Raises
    ------
    ValueError
        消費記録が空、戻し先が欠けている、残量が負、消費量がゼロ以下、
        または量が有限でない場合。
    """
    return _restore_stock(lots, allocations)


def restore_teabag_stock(
    lots: Sequence[BrewStock[int]], allocations: Sequence[BrewAllocation[int]]
) -> list[BrewStock[int]]:
    """取り消したティーバッグの消費量を個数単位で在庫に戻す。

    Parameters
    ----------
    lots : Sequence[BrewStock[int]]
        現在の在庫と残り個数。
    allocations : Sequence[BrewAllocation[int]]
        取り消す記録の在庫別の消費個数。

    Returns
    -------
    list[BrewStock[int]]
        復元後の在庫と残り個数。順序は入力と同じ。

    Raises
    ------
    ValueError
        消費記録が空、戻し先が欠けている、残量が負、または消費量がゼロ以下の場合。
    """
    return _restore_stock(lots, allocations)


def _restore_stock[Amount: (int, Decimal)](
    lots: Sequence[BrewStock[Amount]], allocations: Sequence[BrewAllocation[Amount]]
) -> list[BrewStock[Amount]]:
    """在庫IDごとに記録された消費量を加算する。

    Parameters
    ----------
    lots : Sequence[BrewStock[Amount]]
        現在の在庫と残量。
    allocations : Sequence[BrewAllocation[Amount]]
        取り消す記録の在庫別の消費量。

    Returns
    -------
    list[BrewStock[Amount]]
        入力順の復元後の在庫と残量。

    Raises
    ------
    ValueError
        消費記録が空、戻し先が欠けている、残量が負、消費量がゼロ以下、
        または量が有限でない場合。
    """
    if not allocations:
        raise ValueError("consumption records are required")

    balances: dict[UUID, Amount] = {}
    for lot in lots:
        remaining = lot.remaining
        if (isinstance(remaining, Decimal) and not remaining.is_finite()) or remaining < 0:
            raise ValueError("remaining stock must be finite and nonnegative")
        balances[lot.lot_id] = remaining

    for allocation in allocations:
        lot_id = allocation.lot_id
        if lot_id not in balances:
            raise ValueError("original stock lot is missing")
        consumed = allocation.consumed
        if (isinstance(consumed, Decimal) and not consumed.is_finite()) or consumed <= 0:
            raise ValueError("consumed amount must be finite and greater than 0")
        balances[lot_id] += consumed

    return [BrewStock(lot_id=lot.lot_id, remaining=balances[lot.lot_id]) for lot in lots]


def cap_stock_at_total[Amount: (int, Decimal)](
    lots: Sequence[BrewStock[Amount]], totals: Mapping[UUID, Amount]
) -> list[BrewStock[Amount]]:
    """戻したあとの残量を、在庫ごとの全体量で頭打ちにする。

    淹れたあとにスライダーで残量を直していると、取り消しで戻した量が全体量を
    超えることがある。全体量を超える分は戻さない。

    Parameters
    ----------
    lots : Sequence[BrewStock[Amount]]
        戻したあとの在庫と残量。
    totals : Mapping[UUID, Amount]
        在庫IDごとの全体量。

    Returns
    -------
    list[BrewStock[Amount]]
        全体量を超えないようにした在庫と残量。順序は入力と同じ。

    Raises
    ------
    ValueError
        全体量が分からない在庫がある場合。
    """
    capped: list[BrewStock[Amount]] = []
    for lot in lots:
        if lot.lot_id not in totals:
            raise ValueError("total of the stock lot is unknown")
        remaining = min(lot.remaining, totals[lot.lot_id])
        capped.append(BrewStock(lot_id=lot.lot_id, remaining=remaining))
    return capped
