"""inventory モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from server.modules.inventory.domain.brew import (
    BrewLotStock,
    BrewPlan,
    BrewTea,
    BrewToCancel,
    Cancellation,
    SavedBrew,
    Tip,
)
from server.modules.inventory.domain.lot import Lot, NewLot
from server.modules.inventory.domain.registration import NewTeaFromDraft
from server.shared.db import Connection


@dataclass(frozen=True)
class ProductInfo:
    """JAN コードで見つかった商品情報。取得できなかった項目は None。"""

    name: str
    manufacturer: str | None
    total_grams: Decimal | None
    package_count: int | None


class ProductLookup(Protocol):
    """JAN コードで商品情報を検索するポート。"""

    async def lookup(self, jan_code: str) -> ProductInfo | None:
        """JAN コードに一致する商品を検索する。

        Parameters
        ----------
        jan_code : str
            先頭のゼロを含む JAN コード。

        Returns
        -------
        ProductInfo | None
            一致した商品情報。一致する商品がなければ None。
        """
        ...


class LotRepository(Protocol):
    """ユーザーの在庫（inventory_lots）を読み書きするポート。

    どのメソッドも本人の在庫だけを扱い、他人の在庫は存在しない扱いにする。
    """

    async def get(self, user_id: UUID, lot_id: UUID) -> Lot | None:
        """本人の在庫を1件返す。なければ None。

        変更の前に読むので、トランザクションが終わるまで在庫の行をロックする。
        """
        ...

    async def list_active(self, user_id: UUID) -> list[Lot]:
        """本人の飲み切っていない在庫を返す。"""
        ...

    async def add(self, user_id: UUID, new_lot: NewLot) -> Lot:
        """在庫を1件作って返す。"""
        ...

    async def update(self, user_id: UUID, lot: Lot) -> Lot | None:
        """本人の在庫を上書きして返す。本人の在庫でなければ None。"""
        ...

    async def delete(self, user_id: UUID, lot_id: UUID) -> bool:
        """本人の在庫の行を消す。消したら True。"""
        ...

    async def get_tea_form(self, user_id: UUID, tea_id: UUID) -> str | None:
        """共有か本人専用の茶葉の形態を返す。見えない茶葉なら None。"""
        ...


class VisionReader(Protocol):
    """写真と指示文を受け取り、画像認識モデルの応答を返す。"""

    async def read(self, photos: Sequence[bytes], *, prompt: str) -> str: ...


@dataclass(frozen=True)
class InventoryAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """

    lots: Callable[[Connection], LotRepository]
    brews: Callable[[Connection], BrewRepository]
    tips: Callable[[Connection], TipRepository]
    clock: Clock
    shared_teas: Callable[[Connection], SharedTeaRegistrar]
    product_lookup: ProductLookup | None = None


class BrewRepository(Protocol):
    """淹れた記録の追加・取り消しで、茶葉・在庫・記録を読み書きするポート。"""

    async def find_tea(self, user_id: UUID, tea_id: UUID) -> BrewTea | None:
        """本人に見える茶葉（共有か本人専用）と、本人の蒸らし時間のメモを返す。"""
        ...

    async def lock_lots(self, user_id: UUID, tea_id: UUID) -> list[BrewLotStock]:
        """本人のその茶葉の、飲み切っていない在庫を行ロックして返す。"""
        ...

    async def save_brew(self, plan: BrewPlan) -> SavedBrew:
        """淹れた記録と減らした在庫ごとの量を追加し、在庫の残量・開封日を更新する。"""
        ...

    async def lock_brew(self, user_id: UUID, brew_id: UUID) -> BrewToCancel | None:
        """本人の淹れた記録と、減らした在庫を行ロックして返す。"""
        ...

    async def save_cancellation(self, cancellation: Cancellation) -> datetime:
        """在庫の残量を戻し、記録に canceled_at を入れる。入れた日時を返す。"""
        ...


class SharedTeaRegistrar(Protocol):
    """カメラ登録の確定で、新しい共有の茶葉を作ってほしい（書き込むのは catalog）。"""

    async def register(self, user_id: UUID, tea: NewTeaFromDraft) -> UUID:
        """共有の茶葉を作って ID を返す。

        users の行がなければ RegistrationOwnerNotFound、JAN が登録済みの共有の茶葉と
        同じなら RegistrationJanCodeTaken を送出する。
        """
        ...


class TipRepository(Protocol):
    """tips を読むポート。"""

    async def pick_random_approved(self) -> Tip | None:
        """承認済みの tips から1件を選ぶ。なければ None。"""
        ...


class Clock(Protocol):
    """今日の日付を返すポート。"""

    def today(self) -> date:
        """今日の日付（日本時間）。"""
        ...
