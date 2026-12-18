"""淹れる・取り消すで使う型と、ユースケースが返すエラー。"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from .brew_lot import BrewLot


class TeaNotFound(Exception):
    """茶葉がない、または他人の専用の茶葉で見えない。"""


class OutOfStock(Exception):
    """淹れられる在庫がない、または杯数分に足りない。"""


class GramsPerCupUnknown(Exception):
    """リーフの1杯分の量が、在庫にも茶葉の推奨にもない。"""


class BrewNotFound(Exception):
    """淹れた記録がない、または他人の記録で見えない。"""


class BrewAlreadyCanceled(Exception):
    """淹れた記録は取り消し済み。"""


@dataclass(frozen=True)
class BrewTea:
    """淹れるときに使う茶葉の情報と、蒸らし時間の候補。"""

    id: UUID
    name: str
    maker: str | None
    form: str
    flavor_name: str | None
    origin_country: str | None
    origin_region: str | None
    description: str | None
    recommended_brew_time_sec: int | None
    recommended_grams_per_cup: Decimal | None
    noted_brew_time_sec: str | None
    """自分用メモ（user_tea_notes）に入っている蒸らし時間。文字列のまま持つ。"""


@dataclass(frozen=True)
class BrewLotStock:
    """淹れる対象になる在庫1件と、その残量。"""

    lot: BrewLot
    remaining_g: Decimal | None
    remaining_count: int | None
    grams_per_cup: Decimal | None


@dataclass(frozen=True)
class LotState:
    """在庫1件の、淹れる・取り消しで変わる値。"""

    id: UUID
    remaining_g: Decimal | None
    remaining_count: int | None
    opened_on: date | None


@dataclass(frozen=True)
class LotUsage:
    """淹れた記録で在庫1件から減らした量。"""

    lot_id: UUID
    consumed_g: Decimal | None
    consumed_count: int | None


@dataclass(frozen=True)
class BrewPlan:
    """保存する淹れた記録と、減らしたあとの在庫。"""

    user_id: UUID
    tea_id: UUID
    cups: int
    consumed_g: Decimal | None
    consumed_count: int | None
    usages: list[LotUsage]
    lots: list[LotState]
    """減らした在庫だけを、減らす順に入れる。"""


@dataclass(frozen=True)
class SavedBrew:
    """保存した淹れた記録。"""

    id: UUID
    tea_id: UUID
    cups: int
    brewed_at: datetime
    consumed_g: Decimal | None
    consumed_count: int | None


@dataclass(frozen=True)
class Tip:
    """承認済みの tips 1件。"""

    id: UUID
    body: str


@dataclass(frozen=True)
class BrewResult:
    """淹れたあとにアプリへ返すもの。"""

    brew: SavedBrew
    lots: list[LotState]
    brew_time_sec: int | None
    tea: BrewTea
    tip: Tip | None


@dataclass(frozen=True)
class CancelLot:
    """取り消す記録で減らした在庫1件と、その今の残量・全体量。"""

    lot_id: UUID
    consumed_g: Decimal | None
    consumed_count: int | None
    remaining_g: Decimal | None
    remaining_count: int | None
    total_g: Decimal | None
    total_count: int | None
    opened_on: date | None


@dataclass(frozen=True)
class BrewToCancel:
    """取り消す淹れた記録。lots は在庫が消えていれば空になる。"""

    id: UUID
    canceled_at: datetime | None
    lots: list[CancelLot]


@dataclass(frozen=True)
class Cancellation:
    """保存する取り消し。lots は戻したあとの在庫。"""

    brew_id: UUID
    lots: list[LotState]


@dataclass(frozen=True)
class CancelResult:
    """取り消したあとにアプリへ返すもの。"""

    brew_id: UUID
    canceled_at: datetime
    lots: list[LotState]
