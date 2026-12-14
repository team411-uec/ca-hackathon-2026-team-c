"""catalog の HTTP の入口（api.md の「茶葉」）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from server.modules.catalog.ports import CatalogAdapters


def get_adapters(request: Request) -> CatalogAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: CatalogAdapters = request.app.state.catalog
    return adapters


Adapters = Annotated[CatalogAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["catalog"])
