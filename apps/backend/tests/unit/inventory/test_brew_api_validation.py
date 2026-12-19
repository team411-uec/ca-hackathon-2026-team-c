"""淹れる API（#39）の入力の検証と認証のテスト。DB は使わない。

DB の接続は偽物に差し替える。入力が不正なリクエストは、ユースケースや DB に届く前に
FastAPI が 422 で断るので、DB がなくても確かめられる。
"""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Any, cast
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db

USER_ID = UUID("d9428888-122b-11e1-b85c-61cd3cbb3210")
TEA_ID = UUID("0b6c1a51-6a3c-4c39-9b7e-2f0a7d6c0d11")


def _make_client(*, authenticated: bool) -> Iterator[TestClient]:
    test_app = create_app()

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    if authenticated:
        test_app.dependency_overrides[get_current_user_id] = lambda: USER_ID
    with TestClient(
        test_app,
        backend_options={"loop_factory": asyncio.SelectorEventLoop},
        raise_server_exceptions=False,
    ) as client:
        yield client


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield from _make_client(authenticated=True)


@pytest.fixture
def anonymous_client() -> Iterator[TestClient]:
    yield from _make_client(authenticated=False)


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"cups": 0}, id="0杯（下限1の1つ下）"),
        pytest.param({"cups": -1}, id="負の杯数"),
        pytest.param({"cups": 2**31}, id="DBのintに入らない杯数（#124）"),
        pytest.param({"cups": 1.5}, id="小数の杯数"),
        pytest.param({"cups": "two"}, id="数でない杯数"),
        pytest.param({"cups": None}, id="杯数がnull"),
        pytest.param({}, id="杯数がない"),
    ],
)
def test_brew_rejects_invalid_cups_with_422(client: TestClient, body: dict[str, Any]):
    # 杯数は1以上の整数だけを受け付け、それ以外は 422 で断る。
    response = client.post(f"/v1/teas/{TEA_ID}/brews", json=body)

    assert response.status_code == 422


def test_brew_rejects_non_uuid_tea_id_with_422(client: TestClient):
    # 茶葉 ID が UUID の形でなければ 422。
    response = client.post("/v1/teas/not-a-uuid/brews", json={"cups": 1})

    assert response.status_code == 422


def test_cancel_rejects_non_uuid_brew_id_with_422(client: TestClient):
    # 記録 ID が UUID の形でなければ 422。
    response = client.delete("/v1/brews/not-a-uuid")

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        pytest.param("POST", f"/v1/teas/{TEA_ID}/brews", {"cups": 1}, id="淹れる"),
        pytest.param("DELETE", f"/v1/brews/{TEA_ID}", None, id="取り消す"),
        pytest.param("GET", "/v1/tips/random", None, id="tips"),
    ],
)
def test_brew_endpoints_require_login(
    anonymous_client: TestClient, method: str, path: str, body: dict[str, Any] | None
):
    # 淹れる・取り消す・tips の API は、Authorization ヘッダーがなければ 401 を返す。
    response = anonymous_client.request(method, path, json=body)

    assert response.status_code == 401
