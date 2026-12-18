"""account の HTTP の入口（api.md の「ユーザー・好み」）。"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from server.modules.account.application.get_me import get_me as get_me_use_case
from server.modules.account.domain.user import UserNotFound
from server.modules.account.ports import AccountAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db


def get_adapters(request: Request) -> AccountAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: AccountAdapters = request.app.state.account
    return adapters


Adapters = Annotated[AccountAdapters, Depends(get_adapters)]


class MeResponse(BaseModel):
    """GET /me が返す、認証済みユーザーの最小プロフィール。"""

    id: UUID


router = APIRouter(prefix="/v1", tags=["account"])


@router.get("/me", response_model=MeResponse)
async def get_me_endpoint(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    connection: Db,
    adapters: Adapters,
) -> MeResponse:
    """認証済みユーザーの行を用意し、ユーザーIDを返す。"""
    try:
        user = await get_me_use_case(user_id, adapters.users(connection))
    except UserNotFound:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return MeResponse(id=user.id)
