"""account の HTTP の入口（api.md の「ユーザー・好み」）。"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from server.modules.account.application.get_me import get_me as get_me_use_case
from server.modules.account.ports import AccountAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Db


def get_adapters(request: Request) -> AccountAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: AccountAdapters = request.app.state.account
    return adapters


Adapters = Annotated[AccountAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["account"])


@router.get("/me")
async def get_me_endpoint(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    connection: Db,
    adapters: Adapters,
) -> dict[str, str]:
    """認証済みユーザーの行を用意し、ユーザーIDを返す。"""
    # 暫定: users行の作成とID返却まで。表示名・好みのレスポンスは仕様確定後に追加する。
    user = await get_me_use_case(user_id, adapters.users(connection))
    return {"id": str(user.id)}
