"""FastAPI の起動と、アダプタの組み立て。

出口のアダプタを作ってモジュールに渡すのは、このファイルだけ（docs/backend.md の「組み立て方」）。
"""

from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from functools import partial

from fastapi import APIRouter, FastAPI, HTTPException, status
from httpx import AsyncClient
from pydantic import SecretStr

from server.config import RegistrationStorageSettings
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
from server.modules.inventory.application.analyze_registration import analyze_registration
from server.modules.inventory.ports import (
    FindSimilarTeas,
    InventoryAdapters,
    RegistrationAnalyzer,
    SavePhoto,
)
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.modules.recommendation.ports import RecommendationAdapters
from server.shared.db import Connection, Db, close_pool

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


@asynccontextmanager
async def open_registration_photo_saver(
    *, supabase_url: str, service_role_key: SecretStr, expires_in_seconds: int
) -> AsyncGenerator[SavePhoto]:
    """写真保存用の HTTP クライアントを開き、コンテキストの終了時に閉じる。

    Parameters
    ----------
    supabase_url : str
        Supabase プロジェクトの URL。
    service_role_key : SecretStr
        Storage を操作するためのサービスロールキー。
    expires_in_seconds : int
        署名付き URL の有効期間（秒）。

    Yields
    ------
    SavePhoto
        開いている HTTP クライアントを使って写真を保存する非同期関数。
    """
    key = service_role_key.get_secret_value()
    async with AsyncClient(
        base_url=supabase_url,
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
    ) as http:
        yield build_registration_photo_saver(http=http, expires_in_seconds=expires_in_seconds)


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


def build_registration_analyzer(
    db: Connection,
    *,
    user_id: str,
    embedder: ImageEmbedder,
    save_photo: SavePhoto,
    lookup_product: Callable[[str], Awaitable[Mapping[str, object] | None]],
    allow_photo_read: Callable[[str], Awaitable[bool]],
    read_photo: Callable[[bytes], Awaitable[Mapping[str, object] | None]],
) -> RegistrationAnalyzer:
    """利用者とリクエストの DB 接続を使って写真登録の解析を組み立てる。

    Parameters
    ----------
    db : Connection
        登録リクエストに割り当てた DB 接続。
    user_id : str
        認証済みの利用者 ID。
    embedder : ImageEmbedder
        類似検索用に画像をベクトル化する処理。
    save_photo : SavePhoto
        写真を保存して署名付き URL を返す処理。
    lookup_product : Callable
        JAN から商品情報を取得する処理。
    allow_photo_read : Callable
        利用者が写真の読み取りを実行できるか判定する処理。
    read_photo : Callable
        写真から検証済みの下書き項目を取得する処理。

    Returns
    -------
    RegistrationAnalyzer
        写真と任意の JAN を受け取る非同期の解析関数。
    """
    return partial(
        analyze_registration,
        user_id=user_id,
        save_photo=save_photo,
        find_tea_by_jan=build_registration_jan_search(db, user_id=user_id),
        find_similar_teas=build_registration_photo_search(db, user_id=user_id, embedder=embedder),
        lookup_product=lookup_product,
        allow_photo_read=allow_photo_read,
        read_photo=read_photo,
    )


async def save_registration_photo(app: FastAPI, photo: bytes, *, user_id: str) -> str:
    """起動時に登録した写真保存処理で画像を保存し、署名付き URL を返す。

    Parameters
    ----------
    app : FastAPI
        写真保存処理を保持するアプリ。
    photo : bytes
        保存する写真データ。
    user_id : str
        認証済みの利用者 ID。

    Returns
    -------
    str
        保存した写真の署名付き URL。

    Raises
    ------
    HTTPException
        写真保存処理が利用できない場合。
    """
    save_photo: SavePhoto | None = getattr(app.state, "registration_save_photo", None)
    if save_photo is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Registration photo storage is unavailable",
        )
    return await save_photo(photo, user_id=user_id)


def configure_registration(
    app: FastAPI,
    *,
    authenticate: Callable[[str], Awaitable[str | None]],
    embedder: ImageEmbedder,
    lookup_product: Callable[[str], Awaitable[Mapping[str, object] | None]],
    allow_photo_read: Callable[[str], Awaitable[bool]],
    read_photo: Callable[[bytes], Awaitable[Mapping[str, object] | None]],
    save_photo: SavePhoto | None = None,
) -> None:
    """写真登録ルートが使う認証と解析の依存先を登録する。

    Parameters
    ----------
    app : FastAPI
        写真登録の依存先を設定するアプリ。
    authenticate : Callable
        Bearer トークンを検証して利用者 ID または None を返す処理。
    embedder : ImageEmbedder
        類似検索用に画像をベクトル化する処理。
    lookup_product : Callable
        JAN から商品情報を取得する処理。
    allow_photo_read : Callable
        利用者が写真の読み取りを実行できるか判定する処理。
    read_photo : Callable
        写真から検証済みの下書き項目を取得する処理。
    save_photo : SavePhoto or None
        写真を保存する処理。省略時は起動時に登録した処理を使う。
    """
    if save_photo is None:
        save_photo = partial(save_registration_photo, app)
    app.state.inventory = InventoryAdapters(
        authenticate_registration=authenticate,
        registration_analyzer_factory=partial(
            build_registration_analyzer,
            embedder=embedder,
            save_photo=save_photo,
            lookup_product=lookup_product,
            allow_photo_read=allow_photo_read,
            read_photo=read_photo,
        ),
    )


@health.get("/health")
async def check_health() -> dict[str, str]:
    return {"status": "ok"}


@health.get("/health/db")
async def check_database(connection: Db) -> dict[str, str]:
    await connection.execute("SELECT 1")
    return {"database": "ok"}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """アプリの起動中だけ写真保存用の HTTP クライアントを保持する。"""
    try:
        async with AsyncExitStack() as resources:
            storage = RegistrationStorageSettings()
            if storage.supabase_url and storage.supabase_service_role_key.get_secret_value():
                app.state.registration_save_photo = await resources.enter_async_context(
                    open_registration_photo_saver(
                        supabase_url=storage.supabase_url,
                        service_role_key=storage.supabase_service_role_key,
                        expires_in_seconds=300,
                    )
                )
                resources.callback(delattr, app.state, "registration_save_photo")
            yield
    finally:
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
