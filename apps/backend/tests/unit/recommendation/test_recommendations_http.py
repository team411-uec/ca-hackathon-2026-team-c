"""GET/POST /v1/recommendations（AI を使わない仮の版）の HTTP のテスト。

DB の代わりに偽のアダプタを使う。まだない domain の型は、テストの中（_lot）で import する。
"""

import asyncio
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from datetime import date
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.recommendation.adapters.inbound import http as recommendation_http
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
from tests.fakes.recommendation import FakeClock, FakeRefreshStore, FakeStockReader

USER_A = UUID("00000000-0000-4000-8000-00000000000a")
USER_B = UUID("00000000-0000-4000-8000-00000000000b")
TEA_A = UUID("00000000-0000-4000-8000-0000000000a1")
TODAY = date(2026, 12, 19)
ICED_MILK = {"mood": "relaxing", "temperature": "iced", "milk": "with_milk"}


def _lot(tea_id: UUID = TEA_A, *, name: str = "ダージリン", remaining_cups: int = 10) -> Any:
    from server.modules.recommendation.domain.rule_based import StockedLot

    return StockedLot(
        tea_id=tea_id,
        tea_name=name,
        opened_on=None,
        remaining_cups=remaining_cups,
        brew_temp_c=None,
        brew_time_sec=None,
    )


@dataclass
class RecommendationApi:
    """テストから使う、クライアントと偽のアダプタの組。"""

    client: TestClient
    stock: FakeStockReader
    refreshes: FakeRefreshStore
    clock: FakeClock
    current_user: dict[str, UUID] = field(default_factory=dict)

    def login_as(self, user_id: UUID) -> None:
        self.current_user["id"] = user_id


@pytest.fixture
def api() -> Iterator[RecommendationApi]:
    """認証・DB・recommendation のアダプタを偽物に差し替えたクライアントを作る。"""
    test_app = create_app()
    stock = FakeStockReader()
    refreshes = FakeRefreshStore()
    clock = FakeClock(TODAY)
    current_user = {"id": USER_A}

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: current_user["id"]
    test_app.dependency_overrides[recommendation_http.get_adapters] = lambda: SimpleNamespace(
        stock=lambda _connection: stock,
        refreshes=lambda _connection: refreshes,
        clock=clock,
    )

    with TestClient(
        test_app, backend_options={"loop_factory": asyncio.SelectorEventLoop}
    ) as client:
        yield RecommendationApi(
            client=client,
            stock=stock,
            refreshes=refreshes,
            clock=clock,
            current_user=current_user,
        )


# ---- GET /v1/recommendations ----


# 在庫からの候補と在庫にない候補を返し、まだ提案し直せる。
def test_get_returns_in_stock_and_out_of_stock(api: RecommendationApi) -> None:
    api.stock.lots[USER_A] = [_lot()]

    response = api.client.get("/v1/recommendations")

    assert response.status_code == 200
    body = response.json()
    assert body["can_refresh"] is True
    items = body["items"]
    assert [item["in_stock"] for item in items] == [True, False]
    assert items[0]["tea_id"] == str(TEA_A)
    assert items[0]["name"] == "ダージリン"
    assert items[1]["tea_id"] is None
    for item in items:
        assert set(item) == {"tea_id", "name", "in_stock", "reason", "drink", "brew"}
        assert item["reason"]
        assert item["drink"]
        assert item["brew"]


# 在庫がなくても、在庫にない候補を1件返す。
def test_get_with_empty_stock(api: RecommendationApi) -> None:
    response = api.client.get("/v1/recommendations")

    assert response.status_code == 200
    assert [item["in_stock"] for item in response.json()["items"]] == [False]


# lat・lon は受け取るが、仮の版では使わない。
def test_get_accepts_lat_lon(api: RecommendationApi) -> None:
    response = api.client.get("/v1/recommendations", params={"lat": 35.68, "lon": 139.76})

    assert response.status_code == 200


# GET だけでは保存しない（DB に書かない）。
def test_get_does_not_save(api: RecommendationApi) -> None:
    api.client.get("/v1/recommendations")

    assert api.refreshes.saved == {}


# ---- POST /v1/recommendations ----


# 条件を送ると、条件に合わせた提案を返し、その日はもう提案し直せない。
def test_post_returns_suggestions_for_conditions(api: RecommendationApi) -> None:
    api.stock.lots[USER_A] = [_lot()]

    response = api.client.post("/v1/recommendations", json=ICED_MILK)

    assert response.status_code == 200
    body = response.json()
    assert body["can_refresh"] is False
    assert all(item["drink"] == "アイス・ミルクティー" for item in body["items"])
    assert body["items"][-1]["name"] == "アッサム"
    assert USER_A in api.refreshes.saved


# 提案し直したあとの GET は、提案し直した結果を返す。
def test_get_after_post_returns_refreshed(api: RecommendationApi) -> None:
    api.stock.lots[USER_A] = [_lot()]
    posted = api.client.post("/v1/recommendations", json=ICED_MILK).json()

    response = api.client.get("/v1/recommendations")

    assert response.status_code == 200
    assert response.json() == posted


# 同じ日の2回目の提案し直しは 429。
def test_second_post_same_day_is_429(api: RecommendationApi) -> None:
    assert api.client.post("/v1/recommendations", json=ICED_MILK).status_code == 200

    response = api.client.post("/v1/recommendations", json=ICED_MILK)

    assert response.status_code == 429


# 次の日になれば、GET は新しく作り、また提案し直せる。
def test_next_day_resets_refresh(api: RecommendationApi) -> None:
    assert api.client.post("/v1/recommendations", json=ICED_MILK).status_code == 200
    api.clock.current = date(2026, 12, 20)

    got = api.client.get("/v1/recommendations").json()
    posted = api.client.post("/v1/recommendations", json=ICED_MILK)

    assert got["can_refresh"] is True
    assert all(item["drink"] == "ホット・ストレート" for item in got["items"])
    assert posted.status_code == 200


# ほかの人が提案し直しても、自分は影響を受けない。
def test_refresh_is_per_user(api: RecommendationApi) -> None:
    api.client.post("/v1/recommendations", json=ICED_MILK)
    api.login_as(USER_B)

    assert api.client.get("/v1/recommendations").json()["can_refresh"] is True
    assert api.client.post("/v1/recommendations", json=ICED_MILK).status_code == 200


# 条件の値が決まった選択肢でない・足りない・余計な項目があるときは 422。
@pytest.mark.parametrize(
    "body",
    [
        {**ICED_MILK, "mood": "sleepy"},
        {**ICED_MILK, "temperature": "warm"},
        {**ICED_MILK, "milk": "soy"},
        {"mood": "relaxing", "temperature": "hot"},
        {**ICED_MILK, "extra": 1},
    ],
)
def test_post_rejects_invalid_conditions(api: RecommendationApi, body: dict[str, object]) -> None:
    response = api.client.post("/v1/recommendations", json=body)

    assert response.status_code == 422
    assert api.refreshes.saved == {}


# public.users の行がない（GET /me の前の）ユーザーが提案し直すと 401。
def test_post_without_user_row_is_401(api: RecommendationApi) -> None:
    api.refreshes.missing_users.add(USER_A)

    response = api.client.post("/v1/recommendations", json=ICED_MILK)

    assert response.status_code == 401
