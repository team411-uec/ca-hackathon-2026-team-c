"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from functools import partial
from typing import TYPE_CHECKING

from fastapi import APIRouter, FastAPI

from server.modules.account.adapters.inbound import http as account_http
from server.modules.account.ports import AccountAdapters
from server.modules.catalog.adapters.inbound import http as catalog_http
from server.modules.catalog.adapters.outbound.find_tea_by_jan import find_tea_by_jan
from server.modules.catalog.adapters.outbound.image_storage import ImageStorage
from server.modules.catalog.adapters.outbound.pg_similar_tea_finder import PgSimilarTeaFinder
from server.modules.catalog.adapters.outbound.storage_http_client import StorageHttpClient
from server.modules.catalog.api import find_similar_teas_by_photo
from server.modules.catalog.ports import CatalogAdapters, ImageEmbedder
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.modules.inventory.ports import FindSimilarTeas, InventoryAdapters, SavePhoto
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.db import Connection, Db, close_pool

if TYPE_CHECKING:
    from httpx import AsyncClient

health = APIRouter(tags=["health"])


def build_registration_photo_saver(*, http: AsyncClient, expires_in_seconds: int) -> SavePhoto:
    """写真登録に渡す、画像保存と署名付き URL 発行の処理を組み立てる。

    Parameters
    ----------
    http : AsyncClient
        Storage の接続先と認証が設定済みの HTTP クライアント。
    expires_in_seconds : int
        署名付き URL の有効期間（秒）。

    Returns
    -------
    SavePhoto
        写真と利用者 ID を受け取り、署名付き URL を返す非同期関数。
    """
    client = StorageHttpClient(http=http, expires_in_seconds=expires_in_seconds)
    return ImageStorage(client=client).save_photo


def build_registration_jan_search(
    db: Connection, *, user_id: str
) -> Callable[[str], Awaitable[str | None]]:
    """写真登録に渡す、利用者が閲覧できる茶葉の JAN 検索を組み立てる。

    Parameters
    ----------
    db : Connection
        登録リクエストに割り当てた DB 接続。
    user_id : str
        認証済みの利用者 ID。

    Returns
    -------
    Callable[[str], Awaitable[str | None]]
        JAN を受け取り、一致した茶葉の ID または None を返す非同期関数。
    """

    async def search(jan_code: str) -> str | None:
        return await find_tea_by_jan(db, jan_code=jan_code, user_id=user_id)

    return search


def build_registration_photo_search(
    db: Connection, *, user_id: str, embedder: ImageEmbedder
) -> FindSimilarTeas:
    """写真登録に渡す、利用者が閲覧できる茶葉の画像検索を組み立てる。

    Parameters
    ----------
    db : Connection
        登録リクエストに割り当てた DB 接続。
    user_id : str
        認証済みの利用者 ID。
    embedder : ImageEmbedder
        写真から類似検索用のベクトルを作る処理。

    Returns
    -------
    FindSimilarTeas
        写真と取得件数を受け取る非同期の検索関数。
    """
    finder = PgSimilarTeaFinder(db, user_id=user_id)
    return partial(find_similar_teas_by_photo, embedder=embedder, finder=finder)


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
    app.state.catalog = CatalogAdapters()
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
