"""recommendation モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Protocol
from uuid import UUID

from server.modules.recommendation.domain.rule_based import StockedLot, Suggestion
from server.shared.db import Connection


class StockReader(Protocol):
    """おすすめの入力にする在庫を読む。"""

    async def list_stock(self, user_id: UUID) -> list[StockedLot]:
        """ユーザーの飲み切っていない在庫を返す。"""
        ...


class RefreshStore(Protocol):
    """提案し直した結果を、ユーザーごとに日付つきで1件持つ（recommendation_cache）。"""

    async def get(self, user_id: UUID, on: date) -> list[Suggestion] | None:
        """その日に提案し直した結果を返す。なければ None。"""
        ...

    async def save(self, user_id: UUID, on: date, items: Sequence[Suggestion]) -> None:
        """提案し直した結果を保存する（前の日の結果は上書き）。

        public.users の行がなければ RecommendationOwnerNotFound を投げる。
        """
        ...


class Clock(Protocol):
    """今日の日付（日本時間）を返す。"""

    def today(self) -> date:
        """今日の日付を返す。"""
        ...


@dataclass(frozen=True)
class RecommendationAdapters:
    """出口のアダプタの一式。DB を使うアダプタは、接続を受け取ってアダプタを返す関数で持つ。"""

    stock: Callable[[Connection], StockReader]
    refreshes: Callable[[Connection], RefreshStore]
    clock: Clock
