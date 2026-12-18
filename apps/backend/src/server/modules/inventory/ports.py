"""inventory モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from server.modules.inventory.domain.lot import Lot, NewLot
from server.shared.db import Connection


class LotRepository(Protocol):
    """ユーザーの在庫（inventory_lots）を読み書きするポート。

    どのメソッドも本人の在庫だけを扱い、他人の在庫は存在しない扱いにする。
    """

    async def get(self, user_id: UUID, lot_id: UUID) -> Lot | None:
        """本人の在庫を1件返す。なければ None。"""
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


@dataclass(frozen=True)
class InventoryAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """

    lots: Callable[[Connection], LotRepository]
