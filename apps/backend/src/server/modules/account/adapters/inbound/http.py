"""account の HTTP の入口（api.md の「ユーザー・好み」）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from server.modules.account.ports import AccountAdapters


def get_adapters(request: Request) -> AccountAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: AccountAdapters = request.app.state.account
    return adapters


Adapters = Annotated[AccountAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["account"])
