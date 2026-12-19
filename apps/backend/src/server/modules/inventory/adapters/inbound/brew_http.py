"""inventory の HTTP の入口のうち、api.md の「淹れる」（淹れる・取り消す・tips）。"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, StrictInt

from server.modules.inventory.adapters.inbound.http import Adapters
from server.modules.inventory.application.brew_tea import brew_tea
from server.modules.inventory.application.cancel_brew import cancel_brew
from server.modules.inventory.application.get_random_tip import get_random_tip
from server.modules.inventory.domain.brew import (
    BrewAlreadyCanceled,
    BrewNotFound,
    BrewTea,
    GramsPerCupUnknown,
    LotState,
    OutOfStock,
    SavedBrew,
    TeaNotFound,
    Tip,
)
from server.shared.auth import get_current_user_id
from server.shared.db import Db
from server.shared.limits import PG_INT_MAX

CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]

router = APIRouter(prefix="/v1", tags=["inventory"])


def _number(value: Decimal | None) -> float | None:
    """g の量を JSON の数値で返すため、Decimal を float にする。"""
    return None if value is None else float(value)


class BrewRequest(BaseModel):
    """POST /teas/{tea_id}/brews の本文。"""

    cups: Annotated[StrictInt, Field(ge=1, le=PG_INT_MAX)]


class BrewRecordResponse(BaseModel):
    """追加した淹れた記録。量はリーフなら g（consumed_g）、ティーバッグなら個数。"""

    id: UUID
    tea_id: UUID
    cups: int
    brewed_at: datetime
    consumed_g: float | None
    consumed_count: int | None

    @classmethod
    def from_domain(cls, brew: SavedBrew) -> BrewRecordResponse:
        return cls(
            id=brew.id,
            tea_id=brew.tea_id,
            cups=brew.cups,
            brewed_at=brew.brewed_at,
            consumed_g=_number(brew.consumed_g),
            consumed_count=brew.consumed_count,
        )


class LotResponse(BaseModel):
    """淹れる・取り消しで変わった在庫1件の、変わったあとの値。"""

    id: UUID
    remaining_g: float | None
    remaining_count: int | None
    opened_on: date | None

    @classmethod
    def from_domain(cls, lot: LotState) -> LotResponse:
        return cls(
            id=lot.id,
            remaining_g=_number(lot.remaining_g),
            remaining_count=lot.remaining_count,
            opened_on=lot.opened_on,
        )


class BrewTeaResponse(BaseModel):
    """タイマーの下に出す茶葉の情報。"""

    id: UUID
    name: str
    maker: str | None
    form: str
    flavor_name: str | None
    origin_country: str | None
    origin_region: str | None
    description: str | None

    @classmethod
    def from_domain(cls, tea: BrewTea) -> BrewTeaResponse:
        return cls(
            id=tea.id,
            name=tea.name,
            maker=tea.maker,
            form=tea.form,
            flavor_name=tea.flavor_name,
            origin_country=tea.origin_country,
            origin_region=tea.origin_region,
            description=tea.description,
        )


class TipResponse(BaseModel):
    """tips 1件。"""

    id: UUID
    body: str

    @classmethod
    def from_domain(cls, tip: Tip) -> TipResponse:
        return cls(id=tip.id, body=tip.body)


class BrewResponse(BaseModel):
    """POST /teas/{tea_id}/brews の結果。lots は減らした在庫だけを、減らす順に入れる。"""

    brew: BrewRecordResponse
    lots: list[LotResponse]
    brew_time_sec: int | None
    tea: BrewTeaResponse
    tip: TipResponse | None


class CancelResponse(BaseModel):
    """DELETE /brews/{brew_id} の結果。lots は戻したあとの在庫（在庫が消えていれば空）。"""

    brew_id: UUID
    canceled_at: datetime
    lots: list[LotResponse]


@router.post(
    "/teas/{tea_id}/brews",
    status_code=status.HTTP_201_CREATED,
    response_model=BrewResponse,
)
async def post_brew(
    tea_id: UUID,
    request: BrewRequest,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> BrewResponse:
    """杯数分の淹れた記録を追加して在庫を減らし、蒸らし時間・茶葉情報・tips を返す。"""
    try:
        result = await brew_tea(
            user_id,
            tea_id,
            request.cups,
            brews=adapters.brews(connection),
            tips=adapters.tips(connection),
            clock=adapters.clock,
        )
    except TeaNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Tea not found") from None
    except OutOfStock:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Out of stock") from None
    except GramsPerCupUnknown:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Grams per cup is unknown") from None
    return BrewResponse(
        brew=BrewRecordResponse.from_domain(result.brew),
        lots=[LotResponse.from_domain(lot) for lot in result.lots],
        brew_time_sec=result.brew_time_sec,
        tea=BrewTeaResponse.from_domain(result.tea),
        tip=None if result.tip is None else TipResponse.from_domain(result.tip),
    )


@router.delete("/brews/{brew_id}", response_model=CancelResponse)
async def delete_brew(
    brew_id: UUID,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> CancelResponse:
    """淹れた記録を取り消して、減らした量を在庫に戻す。"""
    try:
        result = await cancel_brew(user_id, brew_id, brews=adapters.brews(connection))
    except BrewNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Brew not found") from None
    except BrewAlreadyCanceled:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Brew already canceled") from None
    return CancelResponse(
        brew_id=result.brew_id,
        canceled_at=result.canceled_at,
        lots=[LotResponse.from_domain(lot) for lot in result.lots],
    )


@router.get(
    "/tips/random",
    response_model=TipResponse,
    # tips は全ユーザー共通だが、ログインしている人にだけ返す
    dependencies=[Depends(get_current_user_id)],
)
async def get_tip(connection: Db, adapters: Adapters) -> TipResponse:
    """承認済みの tips を1件返す。承認済みが1件もなければ 404。"""
    tip = await get_random_tip(adapters.tips(connection))
    if tip is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="No approved tip")
    return TipResponse.from_domain(tip)
