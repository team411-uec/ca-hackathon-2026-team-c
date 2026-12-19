"""catalog の HTTP の入口（api.md の「茶葉」）。"""

import dataclasses
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

from server.modules.catalog.application.create_private_tea import create_private_tea
from server.modules.catalog.application.rate_tea import rate_tea
from server.modules.catalog.application.search_teas import search_teas
from server.modules.catalog.application.show_tea import show_tea
from server.modules.catalog.domain.rating import Rating
from server.modules.catalog.domain.tea import NewTea, Tea, TeaNotFound, TeaOwnerNotFound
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


class RatingRequest(BaseModel):
    """PUT /teas/{tea_id}/rating の本文。知らない項目は 422 にする。"""

    model_config = ConfigDict(extra="forbid")

    stars: Annotated[StrictInt, Field(ge=1, le=3)]
    memo: str | None = None

    @field_validator("memo")
    @classmethod
    def _reject_nul(cls, value: str | None) -> str | None:
        """メモに NUL があれば拒否する（PostgreSQL の text には保存できないため）。"""
        if value is not None and "\x00" in value:
            raise ValueError("text must not contain NUL characters")
        return value


class RatingResponse(BaseModel):
    """保存した星評価。"""

    stars: int
    memo: str | None
    updated_at: datetime

    @classmethod
    def of(cls, rating: Rating) -> RatingResponse:
        """ドメインの Rating から作る。"""
        return cls(stars=rating.stars, memo=rating.memo, updated_at=rating.updated_at)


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


@router.put("/teas/{tea_id}/rating", response_model=RatingResponse)
async def rate_tea_endpoint(
    tea_id: UUID,
    body: RatingRequest,
    user_id: CurrentUserId,
    connection: Db,
    adapters: Adapters,
) -> RatingResponse:
    """見える茶葉に星（1〜3）とメモを保存する。

    存在しない茶葉と他人の専用茶葉は区別せず 404 にする。
    public.users の行がまだない（GET /v1/me を呼ぶ前の）ユーザーには、
    GET /v1/me と同じく 401 を返す。
    """
    try:
        rating = await rate_tea(
            user_id,
            tea_id,
            stars=body.stars,
            memo=body.memo,
            teas=adapters.teas(connection),
            ratings=adapters.ratings(connection),
        )
    except TeaNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tea not found") from None
    except TeaOwnerNotFound:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return RatingResponse.of(rating)
