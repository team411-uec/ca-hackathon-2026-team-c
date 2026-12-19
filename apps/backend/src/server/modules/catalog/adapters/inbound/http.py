"""catalog の HTTP の入口（api.md の「茶葉」）。"""

import dataclasses
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from server.modules.catalog.application.create_private_tea import create_private_tea
from server.modules.catalog.application.delete_tea_note import delete_tea_note
from server.modules.catalog.application.save_tea_note import save_tea_note
from server.modules.catalog.application.search_teas import search_teas
from server.modules.catalog.application.show_tea import show_tea
from server.modules.catalog.domain.tea import NewTea, Tea, TeaNotFound, TeaOwnerNotFound
from server.modules.catalog.domain.tea_note import InvalidNoteValue, UnknownNoteField
from server.modules.catalog.ports import CatalogAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db
from server.shared.limits import PG_INT_MAX


def get_adapters(request: Request) -> CatalogAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: CatalogAdapters = request.app.state.catalog
    return adapters


Adapters = Annotated[CatalogAdapters, Depends(get_adapters)]
CurrentUserId = Annotated[UUID, Depends(get_current_user_id)]

router = APIRouter(prefix="/v1", tags=["catalog"])


class TeaResponse(BaseModel):
    """茶葉1件（teas の値だけ。自分用メモ・出どころは重ねない）。owner_user_id が null なら共有。"""

    id: UUID
    owner_user_id: UUID | None
    name: str
    form: Literal["teabag", "leaf"]
    maker: str | None
    jan_code: str | None
    net_weight_g: float | None
    pieces_per_package: int | None
    flavor_type: Literal["flavoured", "scented", "none"] | None
    flavor_name: str | None
    origin_country: str | None
    origin_region: str | None
    elevation_m: int | None
    liquor_color: str | None
    mouthfeel: str | None
    rarity: int | None
    body: int | None
    astringency: int | None
    sweetness: int | None
    seasonal_flush: str | None
    has_tips: bool | None
    caffeine_mg: float | None
    brew_temp_c: int | None
    brew_time_sec: int | None
    leaf_g_per_cup: float | None
    recommended_styles: list[str]
    tags: list[str]
    description: str | None

    @classmethod
    def of(cls, tea: Tea) -> TeaResponse:
        """ドメインの Tea から作る。"""
        return cls.model_validate(dataclasses.asdict(tea))


class NewTeaRequest(BaseModel):
    """POST /teas の本文。範囲は docs/er.md・マイグレーションの CHECK 制約に合わせる。

    所有者はサーバーが決めるので受け取らない。知らない項目は 422 にする。
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    form: Literal["teabag", "leaf"]
    maker: str | None = None
    jan_code: Annotated[str, Field(pattern=r"^([0-9]{8}|[0-9]{13})$")] | None = None
    net_weight_g: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    pieces_per_package: Annotated[int, Field(gt=0, le=PG_INT_MAX)] | None = None
    flavor_type: Literal["flavoured", "scented", "none"] | None = None
    flavor_name: str | None = None
    origin_country: str | None = None
    origin_region: str | None = None
    elevation_m: Annotated[int, Field(ge=0, le=PG_INT_MAX)] | None = None
    liquor_color: str | None = None
    mouthfeel: str | None = None
    rarity: Annotated[int, Field(ge=1, le=3)] | None = None
    body: Annotated[int, Field(ge=1, le=3)] | None = None
    astringency: Annotated[int, Field(ge=1, le=3)] | None = None
    sweetness: Annotated[int, Field(ge=1, le=3)] | None = None
    seasonal_flush: str | None = None
    has_tips: bool | None = None
    caffeine_mg: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    brew_temp_c: Annotated[int, Field(ge=0, le=100)] | None = None
    brew_time_sec: Annotated[int, Field(gt=0, le=PG_INT_MAX)] | None = None
    leaf_g_per_cup: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    recommended_styles: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    description: str | None = None

    @field_validator("*")
    @classmethod
    def _reject_nul(cls, value: object) -> object:
        """文字列（配列の要素を含む）に NUL があれば拒否する。

        PostgreSQL の text には NUL を保存できず、DB で 500 になるため。
        """
        texts = value if isinstance(value, list) else [value]
        if any(isinstance(text, str) and "\x00" in text for text in texts):
            raise ValueError("text must not contain NUL characters")
        return value

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        """前後の空白（全角を含む）を取り除き、空になれば拒否する。"""
        stripped = value.strip()
        if not stripped:
            raise ValueError("name must not be blank")
        return stripped

    def to_draft(self) -> NewTea:
        """ドメインの NewTea にする。"""
        values = self.model_dump()
        values["recommended_styles"] = tuple(self.recommended_styles)
        values["tags"] = tuple(self.tags)
        return NewTea(**values)


@router.get("/teas", response_model=list[TeaResponse])
async def search_teas_endpoint(
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
    q: Annotated[str | None, Query(pattern=r"^[^\x00]*$")] = None,
) -> list[TeaResponse]:
    """共有の茶葉と自分専用の茶葉を、名前・メーカー・タグで探す。q がなければ全件を名前順で返す。"""
    found = await search_teas(user_id, q, teas=adapters.teas(connection))
    return [TeaResponse.of(tea) for tea in found]


@router.post("/teas", response_model=TeaResponse, status_code=status.HTTP_201_CREATED)
async def create_tea_endpoint(
    body: NewTeaRequest,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> TeaResponse:
    """手入力で自分専用の茶葉を作る。

    public.users の行がまだない（GET /v1/me を呼ぶ前の）ユーザーには、
    GET /v1/me と同じく 401 を返す。
    """
    try:
        tea = await create_private_tea(user_id, body.to_draft(), teas=adapters.teas(connection))
    except TeaOwnerNotFound:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return TeaResponse.of(tea)


@router.get("/teas/{tea_id}", response_model=TeaResponse)
async def show_tea_endpoint(
    tea_id: UUID,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> TeaResponse:
    """茶葉の詳細。存在しない茶葉と他人の専用茶葉は区別せず 404 にする。"""
    try:
        tea = await show_tea(user_id, tea_id, teas=adapters.teas(connection))
    except TeaNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tea not found") from None
    return TeaResponse.of(tea)


class NoteRequest(BaseModel):
    """PUT /teas/{tea_id}/notes の本文。使える項目名は NOTEABLE_FIELDS を参照。"""

    model_config = ConfigDict(extra="forbid")

    field_name: str
    value: int | str


@router.put("/teas/{tea_id}/notes", status_code=status.HTTP_204_NO_CONTENT)
async def save_tea_note_endpoint(
    tea_id: UUID,
    body: NoteRequest,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> None:
    """見える茶葉に自分用メモを保存する。見えない茶葉は404、使えない項目名・値は422。"""
    try:
        await save_tea_note(
            user_id,
            tea_id,
            body.field_name,
            body.value,
            teas=adapters.teas(connection),
            notes=adapters.notes(connection),
        )
    except TeaNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tea not found") from None
    except (UnknownNoteField, InvalidNoteValue) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from None


@router.delete("/teas/{tea_id}/notes/{field_name}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tea_note_endpoint(
    tea_id: UUID,
    field_name: str,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> None:
    """見える茶葉から自分用メモを消す。見えない茶葉は404、使えない項目名は422。"""
    try:
        await delete_tea_note(
            user_id,
            tea_id,
            field_name,
            teas=adapters.teas(connection),
            notes=adapters.notes(connection),
        )
    except TeaNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tea not found") from None
    except UnknownNoteField as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from None
