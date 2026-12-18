"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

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
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    yield
    await close_pool()


def create_app() -> FastAPI:
    app = FastAPI(title="Team C API", lifespan=lifespan)

    # 出口のアダプタを組み立てて、モジュールごとに渡す
    app.state.catalog = CatalogAdapters(teas=PgTeaRepository)
    app.state.inventory = InventoryAdapters(
        lots=PgLotRepository,
        brews=PgBrewRepository,
        tips=PgTipRepository,
        clock=SystemClock(),
    )
    app.state.recommendation = RecommendationAdapters()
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
