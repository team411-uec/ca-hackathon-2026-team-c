"""recommendation モジュールのテスト用アダプタ。

ports.py の StockReader・RefreshStore・Clock の偽物。

まだ実装のないドメインの型は、モジュールの読み込み時には import しない。
読み込み時に import すると、このファイルを使うテストファイル全体が収集エラーになるため。
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID


class FakeStockReader:
    """ユーザーごとの在庫をメモリ上に持つ。"""

    def __init__(self) -> None:
        self.lots: dict[UUID, list[Any]] = {}

    async def list_stock(self, user_id: UUID) -> list[Any]:
        return list(self.lots.get(user_id, []))


@dataclass
class FakeRefreshStore:
    """提案し直した結果を、ユーザーごとに1件（日付つき）持つ。"""

    saved: dict[UUID, tuple[date, list[Any]]] = field(default_factory=dict)
    # public.users の行がないユーザー（GET /me の前）を表す
    missing_users: set[UUID] = field(default_factory=set)

    async def get(self, user_id: UUID, on: date) -> list[Any] | None:
        entry = self.saved.get(user_id)
        if entry is None or entry[0] != on:
            return None
        return list(entry[1])

    async def save(self, user_id: UUID, on: date, items: Sequence[Any]) -> None:
        if user_id in self.missing_users:
            from server.modules.recommendation.domain.rule_based import (
                RecommendationOwnerNotFound,
            )

            raise RecommendationOwnerNotFound(str(user_id))
        self.saved[user_id] = (on, list(items))


@dataclass
class FakeClock:
    """テストから日付を進められる時計。"""

    current: date

    def today(self) -> date:
        return self.current
