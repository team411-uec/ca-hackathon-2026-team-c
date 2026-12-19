"""catalog の HTTP の入口（api.md の「茶葉」）。"""

import dataclasses
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel

from server.modules.catalog.api import NewTeaRequest
from server.modules.catalog.application.create_private_tea import create_private_tea
from server.modules.catalog.application.search_teas import search_teas
from server.modules.catalog.application.show_tea import show_tea
from server.modules.catalog.domain.tea import Tea, TeaNotFound, TeaOwnerNotFound
from server.modules.catalog.ports import CatalogAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db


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
