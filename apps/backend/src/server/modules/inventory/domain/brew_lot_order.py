"""淹れるときに消費する在庫の順序を決める。"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID


@dataclass(frozen=True)
class BrewLot:
    """消費順を決めるための在庫情報。"""

    id: UUID
    opened_on: date | None
    purchased_on: date | None
    created_at: datetime


def sort_lots_for_brew(lots: Sequence[BrewLot]) -> list[BrewLot]:
    """開封済みの在庫を優先し、古い在庫から消費する順に並べる。

    開封済みは開封日、未開封は購入日で比較する。購入日が空欄の場合は
    登録日を使う。比較日が同じなら登録日時、次いで在庫IDの昇順に並べる。

    Parameters
    ----------
    lots : Sequence[BrewLot]
        同じ茶葉の在庫の列。

    Returns
    -------
    list[BrewLot]
        消費の優先順に並べた新しいリスト。
    """
    return sorted(
        lots,
        key=lambda lot: (
            lot.opened_on is None,
            lot.opened_on or lot.purchased_on or lot.created_at.date(),
            lot.created_at,
            lot.id,
        ),
    )
