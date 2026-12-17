"""淹れるときに使う在庫情報。"""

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
