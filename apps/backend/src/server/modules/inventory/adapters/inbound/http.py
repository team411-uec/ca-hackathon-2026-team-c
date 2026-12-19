"""inventory の HTTP の入口。

api.md の「登録」「在庫」「淹れる」と、/admin/tips、/internal/jobs/stock-alerts。
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field, field_validator

from server.modules.inventory.application.add_lot import add_lot
from server.modules.inventory.application.delete_lot import delete_lot
from server.modules.inventory.application.list_lots import list_lots
from server.modules.inventory.application.update_lot import update_lot
from server.modules.inventory.domain.lot import (
    InvalidLotInput,
    Lot,
    LotNotFound,
    LotPatch,
    NewLotRequest,
    TeaNotFound,
    remaining_cups_of,
)
from server.modules.inventory.ports import InventoryAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db
from server.shared.limits import PG_INT_MAX


def get_adapters(request: Request) -> InventoryAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: InventoryAdapters = request.app.state.inventory
    return adapters


Adapters = Annotated[InventoryAdapters, Depends(get_adapters)]
CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]

router = APIRouter(prefix="/v1", tags=["inventory"])


# ---- 在庫（/lots） ----

Container = Literal["can", "zip_bag", "clip_bag", "box", "sachet"]


class LotCreateBody(BaseModel):
    """POST /lots の本文。リーフは g の3項目、ティーバッグは個数を送る。"""

    tea_id: UUID
    count: int | None = Field(default=None, ge=1, le=PG_INT_MAX, description="ティーバッグの個数")
    total_g: Decimal | None = Field(default=None, gt=0, description="リーフの全体量(g)")
    remaining_ratio: Decimal | None = Field(
        default=None, ge=0, le=1, description="リーフの残りの割合（0〜1）"
    )
    grams_per_cup: Decimal | None = Field(default=None, gt=0, description="1杯分の使用量(g)")
    container: Container | None = None
    purchased_on: date | None = None
    opened_on: date | None = None


class LotPatchBody(BaseModel):
    """PATCH /lots/{lot_id} の本文。送った項目だけを変える。

    container・opened_on は null を送ると未設定に戻す。ほかの項目の null は 422 にする。
    """

    count: int | None = Field(
        default=None, ge=0, le=PG_INT_MAX, description="ティーバッグの残りの個数"
    )
    remaining_ratio: Decimal | None = Field(
        default=None, ge=0, le=1, description="リーフの残りの割合（0〜1）"
    )
    grams_per_cup: Decimal | None = Field(default=None, gt=0, description="1杯分の使用量(g)")
    container: Container | None = None
    opened_on: date | None = None
    finished: bool | None = Field(default=None, description="飲み切ったら true（false は不可）")

    @field_validator("count", "remaining_ratio", "grams_per_cup", "finished", mode="before")
    @classmethod
    def _reject_null(cls, value: object) -> object:
        """消せない項目に null が送られたら拒否する。送らなかった項目はここを通らない。"""
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class LotResponse(BaseModel):
    """在庫1件。g の値は JSON の数値で返す。"""

    id: UUID
    tea_id: UUID
    tea_name: str
    form: str
    total_g: float | None
    remaining_g: float | None
    grams_per_cup: float | None
    remaining_cups: int | None
    total_count: int | None
    remaining_count: int | None
    container: str | None
    purchased_on: date | None
    opened_on: date | None
    finished: bool
    created_at: datetime
    expected_empty_on: date | None = Field(default=None, description="MVP では常に null")
    deterioration_warning: str | None = Field(default=None, description="MVP では常に null")


def _grams(value: Decimal | None) -> float | None:
    """g の値を JSON の数値で返せるよう float にする。"""
    return None if value is None else float(value)


def _to_response(lot: Lot) -> LotResponse:
    """在庫を API の形にする。"""
    return LotResponse(
        id=lot.id,
        tea_id=lot.tea_id,
        tea_name=lot.tea_name,
        form=lot.form,
        total_g=_grams(lot.total_g),
        remaining_g=_grams(lot.remaining_g),
        grams_per_cup=_grams(lot.grams_per_cup),
        remaining_cups=remaining_cups_of(lot),
        total_count=lot.total_count,
        remaining_count=lot.remaining_count,
        container=lot.container,
        purchased_on=lot.purchased_on,
        opened_on=lot.opened_on,
        finished=lot.finished,
        created_at=lot.created_at,
    )


def _not_found(what: str) -> HTTPException:
    """他人のもの・存在しないものを、どちらも 404 にする。"""
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{what} not found")


def _invalid(error: InvalidLotInput) -> HTTPException:
    """形態と合わない入力などを 422 にする。"""
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error))


@router.get("/lots", response_model=list[LotResponse])
async def list_lots_endpoint(
    user_id: CurrentUserId, connection: Db, adapters: Adapters
) -> list[LotResponse]:
    """自分の飲み切っていない在庫の一覧を返す。"""
    lots = await list_lots(user_id, adapters.lots(connection))
    return [_to_response(lot) for lot in lots]


@router.post("/lots", response_model=LotResponse, status_code=status.HTTP_201_CREATED)
async def add_lot_endpoint(
    body: LotCreateBody, user_id: CurrentUserId, connection: Db, adapters: Adapters
) -> LotResponse:
    """見える茶葉に在庫を追加する。見えない茶葉は 404、形態と合わない入力は 422。"""
    request = NewLotRequest(**body.model_dump())
    try:
        lot = await add_lot(user_id, request, adapters.lots(connection))
    except TeaNotFound:
        raise _not_found("Tea") from None
    except InvalidLotInput as error:
        raise _invalid(error) from None
    return _to_response(lot)


@router.patch("/lots/{lot_id}", response_model=LotResponse)
async def update_lot_endpoint(
    lot_id: UUID,
    body: LotPatchBody,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> LotResponse:
    """自分の在庫を変更する。finished: true で飲み切り（行は残る）。"""
    sent = body.model_fields_set
    patch = LotPatch(
        **body.model_dump(),
        clear_container="container" in sent and body.container is None,
        clear_opened_on="opened_on" in sent and body.opened_on is None,
    )
    try:
        lot = await update_lot(user_id, lot_id, patch, adapters.lots(connection))
    except LotNotFound:
        raise _not_found("Lot") from None
    except InvalidLotInput as error:
        raise _invalid(error) from None
    return _to_response(lot)


@router.delete("/lots/{lot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lot_endpoint(
    lot_id: UUID, user_id: CurrentUserId, connection: Db, adapters: Adapters
) -> Response:
    """誤登録の在庫の行を消す。淹れた記録は残る。"""
    try:
        await delete_lot(user_id, lot_id, adapters.lots(connection))
    except LotNotFound:
        raise _not_found("Lot") from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
