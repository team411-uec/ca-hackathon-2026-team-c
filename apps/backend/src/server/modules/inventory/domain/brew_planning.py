"""淹れる・取り消すときの在庫の変化を、#95 の純粋な関数を組み合わせて決める。"""

from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from .brew import (
    BrewLotStock,
    BrewPlan,
    BrewTea,
    BrewToCancel,
    GramsPerCupUnknown,
    LotState,
    LotUsage,
    OutOfStock,
)
from .brew_allocation import allocate_leaf_consumption, allocate_teabag_consumption
from .brew_cancellation import cap_stock_at_total, restore_leaf_stock, restore_teabag_stock
from .brew_consumption import calculate_leaf_consumption
from .brew_lot_opening import get_lot_opening_dates
from .brew_lot_order import sort_lots_for_brew
from .brew_stock import BrewAllocation, BrewStock


def plan_brew(
    user_id: UUID,
    tea: BrewTea,
    lots: Sequence[BrewLotStock],
    cups: int,
    today: date,
) -> BrewPlan:
    """淹れた杯数から、減らす在庫と量、減らしたあとの在庫を決める。

    在庫は開封済み→開封日の古い順（未開封は購入日の古い順）に減らす。
    リーフの1杯分の量は、減らす順で先頭の（残量がある）在庫の grams_per_cup を使い、
    空なら茶葉の推奨の量を使う。未開封の在庫から減らしたら、その在庫の開封日を今日にする。

    Parameters
    ----------
    user_id : UUID
        淹れたユーザーのID。
    tea : BrewTea
        淹れる茶葉。
    lots : Sequence[BrewLotStock]
        その茶葉の、本人の飲み切っていない在庫。順序は問わない。
    cups : int
        淹れた杯数（1以上）。
    today : date
        今日の日付（日本時間）。開封日に使う。

    Returns
    -------
    BrewPlan
        保存する記録と、減らした在庫の減らしたあとの値。

    Raises
    ------
    OutOfStock
        淹れられる在庫がない、または杯数分に足りない場合。
    GramsPerCupUnknown
        リーフの1杯分の量が、在庫にも茶葉の推奨にもない場合。
    """
    if tea.form == "leaf":
        return _plan_leaf_brew(user_id, tea, lots, cups, today)
    return _plan_teabag_brew(user_id, tea, lots, cups, today)


def _plan_leaf_brew(
    user_id: UUID, tea: BrewTea, lots: Sequence[BrewLotStock], cups: int, today: date
) -> BrewPlan:
    """リーフ（g 単位）の淹れた記録を決める。"""
    ordered = _ordered([lot for lot in lots if lot.remaining_g is not None])
    stocks = [
        BrewStock(lot_id=lot.lot.id, remaining=lot.remaining_g or Decimal(0)) for lot in ordered
    ]
    first = next((lot for lot in ordered if (lot.remaining_g or 0) > 0), None)
    if first is None:
        raise OutOfStock
    grams_per_cup = first.grams_per_cup or tea.recommended_grams_per_cup
    if grams_per_cup is None:
        raise GramsPerCupUnknown
    required = calculate_leaf_consumption(cups, grams_per_cup)
    if sum(stock.remaining for stock in stocks) < required:
        raise OutOfStock

    allocations = allocate_leaf_consumption(stocks, required)
    remaining = {stock.lot_id: stock.remaining for stock in stocks}
    opening = _opening_dates(ordered, allocations, today)
    by_id = {lot.lot.id: lot for lot in ordered}
    return BrewPlan(
        user_id=user_id,
        tea_id=tea.id,
        cups=cups,
        consumed_g=required,
        consumed_count=None,
        usages=[
            LotUsage(lot_id=a.lot_id, consumed_g=a.consumed, consumed_count=None)
            for a in allocations
        ],
        lots=[
            LotState(
                id=a.lot_id,
                remaining_g=remaining[a.lot_id] - a.consumed,
                remaining_count=None,
                opened_on=opening.get(a.lot_id, by_id[a.lot_id].lot.opened_on),
            )
            for a in allocations
        ],
    )


def _plan_teabag_brew(
    user_id: UUID, tea: BrewTea, lots: Sequence[BrewLotStock], cups: int, today: date
) -> BrewPlan:
    """ティーバッグ（1杯1個）の淹れた記録を決める。"""
    ordered = _ordered([lot for lot in lots if lot.remaining_count is not None])
    stocks = [BrewStock(lot_id=lot.lot.id, remaining=lot.remaining_count or 0) for lot in ordered]
    if sum(stock.remaining for stock in stocks) < cups:
        raise OutOfStock

    allocations = allocate_teabag_consumption(stocks, cups)
    remaining = {stock.lot_id: stock.remaining for stock in stocks}
    opening = _opening_dates(ordered, allocations, today)
    by_id = {lot.lot.id: lot for lot in ordered}
    return BrewPlan(
        user_id=user_id,
        tea_id=tea.id,
        cups=cups,
        consumed_g=None,
        consumed_count=cups,
        usages=[
            LotUsage(lot_id=a.lot_id, consumed_g=None, consumed_count=a.consumed)
            for a in allocations
        ],
        lots=[
            LotState(
                id=a.lot_id,
                remaining_g=None,
                remaining_count=remaining[a.lot_id] - a.consumed,
                opened_on=opening.get(a.lot_id, by_id[a.lot_id].lot.opened_on),
            )
            for a in allocations
        ],
    )


def _ordered(lots: Sequence[BrewLotStock]) -> list[BrewLotStock]:
    """在庫を、減らす順（sort_lots_for_brew）に並べる。"""
    by_id = {lot.lot.id: lot for lot in lots}
    return [by_id[lot.id] for lot in sort_lots_for_brew([lot.lot for lot in lots])]


def _opening_dates[Amount: (int, Decimal)](
    lots: Sequence[BrewLotStock], allocations: Sequence[BrewAllocation[Amount]], today: date
) -> dict[UUID, date]:
    """減らした未開封の在庫に付ける開封日を返す。"""
    return get_lot_opening_dates(
        [lot.lot for lot in lots], {allocation.lot_id for allocation in allocations}, today
    )


def plan_cancellation(brew: BrewToCancel) -> list[LotState]:
    """取り消す記録で減らした量を在庫に戻し、全体量で頭打ちにした在庫を返す。

    開封日は戻さない。在庫が消えていて戻す先がなければ、空のリストを返す。

    Parameters
    ----------
    brew : BrewToCancel
        取り消す記録と、減らした在庫の今の残量・全体量。

    Returns
    -------
    list[LotState]
        戻したあとの在庫。順序は brew.lots と同じ。

    Raises
    ------
    ValueError
        在庫の残量・全体量・減らした量の単位がそろっていない場合。
    """
    restored_g: dict[UUID, Decimal] = {}
    leaf = [lot for lot in brew.lots if lot.consumed_g is not None]
    if leaf:
        restored = restore_leaf_stock(
            [BrewStock(lot_id=lot.lot_id, remaining=_known(lot.remaining_g)) for lot in leaf],
            [BrewAllocation(lot_id=lot.lot_id, consumed=_known(lot.consumed_g)) for lot in leaf],
        )
        restored_g = _capped(restored, {lot.lot_id: _known(lot.total_g) for lot in leaf})

    restored_count: dict[UUID, int] = {}
    teabag = [lot for lot in brew.lots if lot.consumed_count is not None]
    if teabag:
        restored_counts = restore_teabag_stock(
            [BrewStock(lot_id=lot.lot_id, remaining=_known(lot.remaining_count)) for lot in teabag],
            [
                BrewAllocation(lot_id=lot.lot_id, consumed=_known(lot.consumed_count))
                for lot in teabag
            ],
        )
        restored_count = _capped(
            restored_counts, {lot.lot_id: _known(lot.total_count) for lot in teabag}
        )

    return [
        LotState(
            id=lot.lot_id,
            remaining_g=restored_g.get(lot.lot_id, lot.remaining_g),
            remaining_count=restored_count.get(lot.lot_id, lot.remaining_count),
            opened_on=lot.opened_on,
        )
        for lot in brew.lots
    ]


def _capped[Amount: (int, Decimal)](
    lots: Sequence[BrewStock[Amount]], totals: Mapping[UUID, Amount]
) -> dict[UUID, Amount]:
    """全体量で頭打ちにした残量を、在庫IDで引けるようにする。"""
    return {stock.lot_id: stock.remaining for stock in cap_stock_at_total(lots, totals)}


def _known[Value](value: Value | None) -> Value:
    """量が入っていることを確かめる。単位の列がそろっていなければ ValueError。"""
    if value is None:
        raise ValueError("amount of the stock lot is missing")
    return value


def resolve_brew_time(tea: BrewTea) -> int | None:
    """蒸らし時間を、自分用メモ → 茶葉の推奨の順で決める。

    自分用メモが正の整数として読めなければ、茶葉の推奨を使う。

    Parameters
    ----------
    tea : BrewTea
        自分用メモの値と推奨の蒸らし時間を持つ茶葉。

    Returns
    -------
    int | None
        蒸らし時間（秒）。どちらもなければ None。
    """
    if tea.noted_brew_time_sec is not None:
        try:
            noted = int(tea.noted_brew_time_sec.strip())
        except ValueError:
            noted = 0
        if noted > 0:
            return noted
    return tea.recommended_brew_time_sec
