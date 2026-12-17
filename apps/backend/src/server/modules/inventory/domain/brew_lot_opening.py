"""淹れた記録で新たに開封した在庫を特定する。"""

from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from datetime import date
from uuid import UUID

from .brew_lot import BrewLot


def get_lot_opening_dates(
    lots: Sequence[BrewLot], consumed_lot_ids: AbstractSet[UUID], brewed_on: date
) -> dict[UUID, date]:
    """消費した未開封の在庫に付ける開封日を返す。

    Parameters
    ----------
    lots : Sequence[BrewLot]
        開封日の更新対象になり得る在庫の列。
    consumed_lot_ids : AbstractSet[UUID]
        実際に消費した在庫IDの集合。在庫の列にないIDは除外する。
    brewed_on : date
        紅茶を淹れた日。

    Returns
    -------
    dict[UUID, date]
        新たに開封した在庫のIDと開封日の対応。
    """
    return {
        lot.id: brewed_on for lot in lots if lot.opened_on is None and lot.id in consumed_lot_ids
    }
