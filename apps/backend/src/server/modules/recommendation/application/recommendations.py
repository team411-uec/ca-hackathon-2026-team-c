"""今日のおすすめと、条件を伝えて提案し直すユースケース（AI を使わない仮の版）。"""

from dataclasses import dataclass
from uuid import UUID

from server.modules.recommendation.domain.rule_based import (
    Conditions,
    RefreshLimitReached,
    Suggestion,
    recommend,
)
from server.modules.recommendation.ports import Clock, RefreshStore, StockReader


@dataclass(frozen=True)
class Recommendations:
    """おすすめの候補と、その日まだ提案し直せるか。"""

    items: list[Suggestion]
    can_refresh: bool


async def get_today_recommendations(
    user_id: UUID, *, stock: StockReader, refreshes: RefreshStore, clock: Clock
) -> Recommendations:
    """その日に提案し直していればその結果を、なければ在庫から作った候補を返す（保存しない）。"""
    today = clock.today()
    refreshed = await refreshes.get(user_id, today)
    if refreshed is not None:
        return Recommendations(items=refreshed, can_refresh=False)
    items = recommend(await stock.list_stock(user_id), today)
    return Recommendations(items=items, can_refresh=True)


async def refresh_recommendations(
    user_id: UUID,
    conditions: Conditions,
    *,
    stock: StockReader,
    refreshes: RefreshStore,
    clock: Clock,
) -> Recommendations:
    """条件を加えて提案し直し、結果を保存する。

    Raises
    ------
    RefreshLimitReached
        その日にもう提案し直している場合。
    RecommendationOwnerNotFound
        public.users の行がない場合。
    """
    today = clock.today()
    if await refreshes.get(user_id, today) is not None:
        raise RefreshLimitReached
    items = recommend(await stock.list_stock(user_id), today, conditions)
    await refreshes.save(user_id, today, items)
    return Recommendations(items=items, can_refresh=False)
