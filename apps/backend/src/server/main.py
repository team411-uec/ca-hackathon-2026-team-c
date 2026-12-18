"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, FastAPI

from server.config import YahooSettings
from server.modules.account.adapters.inbound import http as account_http
from server.modules.account.adapters.outbound.pg_user_repository import PgUserRepository
from server.modules.account.ports import AccountAdapters
from server.modules.catalog.adapters.inbound import http as catalog_http
from server.modules.catalog.ports import CatalogAdapters
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.modules.inventory.adapters.outbound.yahoo_product_lookup import YahooProductLookup
from server.modules.inventory.ports import InventoryAdapters
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.db import Db, close_pool

health = APIRouter(tags=["health"])


@health.get("/health")
async def check_health() -> dict[str, str]:
    return {"status": "ok"}


@health.get("/health/db")
async def check_database(connection: Db) -> dict[str, str]:
    await connection.execute("SELECT 1")
    return {"database": "ok"}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    client_id = YahooSettings().yahoo_client_id
    try:
        async with httpx.AsyncClient() as client:
            if client_id and client_id.get_secret_value():
                app.state.inventory = InventoryAdapters(
                    product_lookup=YahooProductLookup(client, client_id.get_secret_value())
                )
            yield
    finally:
        await close_pool()


def create_app() -> FastAPI:
    app = FastAPI(title="Team C API", lifespan=lifespan)

    # 出口のアダプタを組み立てて、モジュールごとに渡す
    app.state.catalog = CatalogAdapters()
    app.state.inventory = InventoryAdapters()
    app.state.recommendation = RecommendationAdapters()
    app.state.account = AccountAdapters(users=PgUserRepository)

    app.include_router(health)
    for router in (
        catalog_http.router,
        inventory_http.router,
        recommendation_http.router,
        account_http.router,
    ):
        app.include_router(router)
    return app


app = create_app()
