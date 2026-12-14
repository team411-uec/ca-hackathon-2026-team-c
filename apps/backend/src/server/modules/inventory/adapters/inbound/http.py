"""inventory の HTTP の入口。

api.md の「登録」「在庫」「淹れる」と、/admin/tips、/internal/jobs/stock-alerts。
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from server.modules.inventory.ports import InventoryAdapters


def get_adapters(request: Request) -> InventoryAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: InventoryAdapters = request.app.state.inventory
    return adapters


Adapters = Annotated[InventoryAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["inventory"])
