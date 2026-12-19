"""inventory の HTTP の入口。

api.md の「登録」「在庫」「淹れる」と、/admin/tips、/internal/jobs/stock-alerts。
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from server.modules.catalog.api import NewTeaRequest
from server.modules.inventory.application.add_lot import add_lot
from server.modules.inventory.application.confirm_registration import confirm_registration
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
from server.modules.inventory.domain.registration import (
    NewTeaFromDraft,
    RegistrationJanCodeTaken,
    RegistrationOwnerNotFound,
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


# ---- 登録の確定（/registrations/confirm） ----

DraftValue = str | int | float | bool | list[str] | None


class RegistrationConfirmBody(BaseModel):
    """POST /registrations/confirm の本文。

    既存の茶葉の tea_id か、新しい茶葉の new_tea の、ちょうど一方を送る。
    在庫の項目は POST /lots と同じ。
    """

    model_config = ConfigDict(extra="forbid")

    tea_id: UUID | None = None
    new_tea: NewTeaRequest | None = None
    ai_draft: dict[str, DraftValue] = Field(
        default_factory=dict, description="analyze が返した下書き（直した項目を編集として残す）"
    )
    count: int | None = Field(default=None, ge=1, le=PG_INT_MAX, description="ティーバッグの個数")
    total_g: Decimal | None = Field(default=None, gt=0, description="リーフの全体量(g)")
    remaining_ratio: Decimal | None = Field(
        default=None, ge=0, le=1, description="リーフの残りの割合（0〜1）"
    )
    grams_per_cup: Decimal | None = Field(default=None, gt=0, description="1杯分の使用量(g)")
    container: Container | None = None
    purchased_on: date | None = None
    opened_on: date | None = None

    @field_validator("ai_draft")
    @classmethod
    def _reject_nul(cls, value: dict[str, DraftValue]) -> dict[str, DraftValue]:
        """下書きの文字列に NUL があれば拒否する（tea_edits の text に保存できないため）。"""
        texts: list[object] = [*value.keys()]
        for item in value.values():
            texts.extend(item if isinstance(item, list) else [item])
        if any(isinstance(text, str) and "\x00" in text for text in texts):
            raise ValueError("text must not contain NUL characters")
        return value

    @model_validator(mode="after")
    def _exactly_one_tea(self) -> RegistrationConfirmBody:
        if (self.tea_id is None) == (self.new_tea is None):
            raise ValueError("send exactly one of tea_id and new_tea")
        return self


@router.post(
    "/registrations/confirm", response_model=LotResponse, status_code=status.HTTP_201_CREATED
)
async def confirm_registration_endpoint(
    body: RegistrationConfirmBody, user_id: CurrentUserId, connection: Db, adapters: Adapters
) -> LotResponse:
    """選んだ茶葉、または新しい共有の茶葉に在庫を作る。

    見えない茶葉は 404、形態と合わない在庫の入力は 422、users の行がなければ 401、
    新しい茶葉の JAN が登録済みの共有の茶葉と同じなら 409。
    """
    if body.new_tea is not None:
        tea: UUID | NewTeaFromDraft = NewTeaFromDraft(
            fields=body.new_tea.model_dump(), ai_draft=body.ai_draft
        )
    else:
        assert body.tea_id is not None
        tea = body.tea_id
    lot_fields = body.model_dump(exclude={"tea_id", "new_tea", "ai_draft"})
    # tea_id はユースケースが決めた茶葉に置き換える
    request = NewLotRequest(tea_id=body.tea_id or UUID(int=0), **lot_fields)
    try:
        lot = await confirm_registration(
            user_id,
            tea,
            request,
            lots=adapters.lots(connection),
            shared_teas=adapters.shared_teas(connection),
        )
    except TeaNotFound:
        raise _not_found("Tea") from None
    except InvalidLotInput as error:
        raise _invalid(error) from None
    except RegistrationJanCodeTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A shared tea with the same JAN code already exists",
        ) from None
    except RegistrationOwnerNotFound:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return _to_response(lot)
