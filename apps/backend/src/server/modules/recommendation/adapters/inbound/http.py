"""recommendation の HTTP の入口（api.md の「リコメンド」。AI を使わない仮の版）。"""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict

from server.modules.recommendation.application.recommendations import (
    Recommendations,
    get_today_recommendations,
    refresh_recommendations,
)
from server.modules.recommendation.domain.rule_based import (
    Conditions,
    RecommendationOwnerNotFound,
    RefreshLimitReached,
)
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db


def get_adapters(request: Request) -> RecommendationAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: RecommendationAdapters = request.app.state.recommendation
    return adapters


Adapters = Annotated[RecommendationAdapters, Depends(get_adapters)]
CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]

router = APIRouter(prefix="/v1", tags=["recommendation"])


class SuggestionResponse(BaseModel):
    """おすすめの候補1件。在庫にない候補は tea_id が null で、name は種類名。"""

    tea_id: UUID | None
    name: str
    in_stock: bool
    reason: str
    drink: str
    brew: str


class RecommendationsResponse(BaseModel):
    """おすすめの候補と、その日まだ提案し直せるか。"""

    items: list[SuggestionResponse]
    can_refresh: bool

    @classmethod
    def of(cls, result: Recommendations) -> RecommendationsResponse:
        return cls(
            items=[
                SuggestionResponse(
                    tea_id=item.tea_id,
                    name=item.name,
                    in_stock=item.in_stock,
                    reason=item.reason,
                    drink=item.drink,
                    brew=item.brew,
                )
                for item in result.items
            ],
            can_refresh=result.can_refresh,
        )


class RefreshRequest(BaseModel):
    """POST /recommendations の本文。提案し直すときの条件。"""

    model_config = ConfigDict(extra="forbid")

    mood: Literal["refreshing", "relaxing", "energizing", "leisurely", "elegant", "adventurous"]
    temperature: Literal["hot", "iced"]
    milk: Literal["with_milk", "no_milk"]


@router.get("/recommendations")
async def get_recommendations(
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lon: Annotated[float | None, Query(ge=-180, le=180)] = None,
) -> RecommendationsResponse:
    """今日のおすすめ。lat・lon は受け取るが、仮の版では使わない。"""
    del lat, lon
    result = await get_today_recommendations(
        user_id,
        stock=adapters.stock(connection),
        refreshes=adapters.refreshes(connection),
        clock=adapters.clock,
    )
    return RecommendationsResponse.of(result)


@router.post("/recommendations")
async def post_recommendations(
    body: RefreshRequest, user_id: CurrentUserId, connection: Db, adapters: Adapters
) -> RecommendationsResponse:
    """条件を加えて提案し直す。同じ日の2回目は 429。"""
    conditions = Conditions(mood=body.mood, temperature=body.temperature, milk=body.milk)
    try:
        result = await refresh_recommendations(
            user_id,
            conditions,
            stock=adapters.stock(connection),
            refreshes=adapters.refreshes(connection),
            clock=adapters.clock,
        )
    except RefreshLimitReached:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, detail="Already refreshed today"
        ) from None
    except RecommendationOwnerNotFound:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return RecommendationsResponse.of(result)
