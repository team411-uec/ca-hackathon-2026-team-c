"""消費量の割り当てに使う在庫と結果の型。"""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class BrewStock[Amount: (int, Decimal)]:
    """割り当て前の在庫残量。"""

    lot_id: UUID
    remaining: Amount


@dataclass(frozen=True)
class BrewAllocation[Amount: (int, Decimal)]:
    """在庫1件に割り当てた消費量。"""

    lot_id: UUID
    consumed: Amount
