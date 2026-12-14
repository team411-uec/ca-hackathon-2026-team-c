"""recommendation の HTTP の入口（api.md の「リコメンド」）。"""

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from server.modules.recommendation.ports import RecommendationAdapters


def get_adapters(request: Request) -> RecommendationAdapters:
    """main.py が組み立てたアダプタの一式を取り出す。"""
    adapters: RecommendationAdapters = request.app.state.recommendation
    return adapters


Adapters = Annotated[RecommendationAdapters, Depends(get_adapters)]

router = APIRouter(prefix="/v1", tags=["recommendation"])
