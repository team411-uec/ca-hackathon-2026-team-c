"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI

from server.config import get_settings
from server.modules.account.adapters.inbound import http as account_http
from server.modules.account.ports import AccountAdapters
from server.modules.catalog.adapters.inbound import http as catalog_http
from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
from server.modules.catalog.adapters.outbound.supabase_image_storage import (
    SupabaseImageStorage,
)
from server.modules.catalog.ports import CatalogAdapters
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.modules.inventory.ports import InventoryAdapters
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.db import Db, close_pool

_image_storage: SupabaseImageStorage | None = None


def _get_image_storage() -> SupabaseImageStorage:
    """SupabaseImageStorage を遅延生成する。

    create_app() で毎回 get_settings() を呼ぶと、SUPABASE_URL・
    SUPABASE_SERVICE_ROLE_KEY が無い環境（.env を置かない CI など）で
    Settings() の構築自体が失敗し、/health など他のエンドポイントの
    テストまで巻き添えで壊れてしまう。shared/db.py の get_pool()（DB
    を初めて使うときにプールを作る）と同じ考え方で、実際に Storage を
    使うときまで設定の読み込みを遅らせる。
    """
    global _image_storage
    if _image_storage is None:
        settings = get_settings()
        _image_storage = SupabaseImageStorage(
            base_url=settings.supabase_url,
            service_role_key=settings.supabase_service_role_key.get_secret_value(),
            bucket="tea-images",
        )
    return _image_storage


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
    app.state.catalog = CatalogAdapters(teas=PgTeaRepository, image_storage=_get_image_storage)
    app.state.inventory = InventoryAdapters()
    app.state.recommendation = RecommendationAdapters()
    app.state.account = AccountAdapters()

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
