"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

import math
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from server.config import get_settings
from server.modules.account.adapters.inbound import http as account_http
from server.modules.account.adapters.outbound.pg_user_repository import PgUserRepository
from server.modules.account.ports import AccountAdapters
from server.modules.catalog.adapters.inbound import http as catalog_http
from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
from server.modules.catalog.ports import CatalogAdapters
from server.modules.inventory.adapters.inbound import brew_http as inventory_brew_http
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.modules.inventory.adapters.outbound.pg_brew_repository import PgBrewRepository
from server.modules.inventory.adapters.outbound.pg_lot_repository import PgLotRepository
from server.modules.inventory.adapters.outbound.pg_tip_repository import PgTipRepository
from server.modules.inventory.adapters.outbound.system_clock import SystemClock
from server.modules.inventory.adapters.outbound.yahoo_product_lookup import YahooProductLookup
from server.modules.inventory.ports import InventoryAdapters, ProductLookup
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.modules.recommendation.adapters.outbound.pg_refresh_store import PgRefreshStore
from server.modules.recommendation.adapters.outbound.pg_stock_reader import PgStockReader
from server.modules.recommendation.adapters.outbound.system_clock import (
    SystemClock as RecommendationClock,
)
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.db import Db, close_pool

_product_lookup: YahooProductLookup | None = None


def _get_product_lookup() -> ProductLookup:
    """YahooProductLookup を遅延生成する。

    create_app() で毎回 get_settings() を呼ぶと、YAHOO_CLIENT_ID が無い環境
    （.env を置かない CI など）で Settings() の構築自体が失敗し、/health など
    他のエンドポイントのテストまで巻き添えで壊れてしまう。shared/db.py の
    get_pool()（DB を初めて使うときにプールを作る）と同じ考え方で、実際に
    商品検索を使うときまで設定の読み込みを遅らせる。
    """
    global _product_lookup
    if _product_lookup is None:
        settings = get_settings()
        if settings.yahoo_client_id is None:
            raise RuntimeError("YAHOO_CLIENT_ID が設定されていません")
        _product_lookup = YahooProductLookup(
            httpx.AsyncClient(), settings.yahoo_client_id.get_secret_value()
        )
    return _product_lookup


health = APIRouter(tags=["health"])


@health.get("/health")
async def check_health() -> dict[str, str]:
    return {"status": "ok"}


@health.get("/health/db")
async def check_database(connection: Db) -> dict[str, str]:
    await connection.execute("SELECT 1")
    return {"database": "ok"}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield
    await close_pool()


def _finite_or_text(value: float) -> float | str:
    """JSON にできない Infinity・NaN を文字列にする。有限の値はそのまま返す。"""
    return value if math.isfinite(value) else str(value)


async def validation_error_handler(_: Request, error: Exception) -> JSONResponse:
    """入力の検査のエラーを 422 で返す（FastAPI の既定と同じ形）。

    既定の処理は、エラーに入った送られた値（Infinity・NaN）を JSON にできず 500 になるので、
    その値だけ文字列にして返す。
    """
    errors = error.errors() if isinstance(error, RequestValidationError) else []
    content = {"detail": jsonable_encoder(errors, custom_encoder={float: _finite_or_text})}
    return JSONResponse(status_code=422, content=content)


def create_app() -> FastAPI:
    app = FastAPI(title="Team C API", lifespan=lifespan)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    # 出口のアダプタを組み立てて、モジュールごとに渡す
    app.state.catalog = CatalogAdapters(teas=PgTeaRepository)
    app.state.inventory = InventoryAdapters(
        lots=PgLotRepository,
        brews=PgBrewRepository,
        tips=PgTipRepository,
        clock=SystemClock(),
        product_lookup=_get_product_lookup,
    )
    app.state.recommendation = RecommendationAdapters(
        stock=PgStockReader, refreshes=PgRefreshStore, clock=RecommendationClock()
    )
    app.state.account = AccountAdapters(users=PgUserRepository)

    app.include_router(health)
    for router in (
        catalog_http.router,
        inventory_http.router,
        recommendation_http.router,
        account_http.router,
        inventory_brew_http.router,
    ):
        app.include_router(router)
    return app


app = create_app()
