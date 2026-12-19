"""淹れる・取り消しがトランザクションで一貫することの統合テスト（#39 の完了条件）。

本物の組み立て（create_app）と本物の DB を使い、淹れた記録の repository（InventoryAdapters.brews）
だけを「本物に書き込ませたあとで例外を投げる」包みに差し替える。リクエストが失敗したら、
記録と在庫の更新が両方とも残らない（ロールバックされる）ことを、別の接続から確かめる。
"""

import dataclasses
from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest

from tests.integration.inventory.brew_db import BrewDb, as_user, open_api, open_brew_db

pytestmark = pytest.mark.integration


class InjectedFailure(Exception):
    """テストでわざと起こす失敗。"""


class FailAfterWrite:
    """本物の repository に処理させたあとで、指定したメソッドだけ例外を投げる包み。

    書き込みを実際に行ってから失敗させるので、ロールバックされなければ DB に跡が残る。
    """

    def __init__(self, inner: Any, method_name: str, calls: list[str]) -> None:
        self._inner = inner
        self._method_name = method_name
        self._calls = calls

    def __getattr__(self, name: str) -> Any:
        attribute = getattr(self._inner, name)
        if name != self._method_name:
            return attribute

        async def write_then_fail(*args: Any, **kwargs: Any) -> Any:
            await attribute(*args, **kwargs)
            self._calls.append(name)
            raise InjectedFailure

        return write_then_fail


def _fail_after(app: Any, method_name: str) -> list[str]:
    """app の淹れた記録の repository を、method_name の書き込み後に失敗する包みに替える。

    Returns
    -------
    list[str]
        失敗させたメソッド名が入るリスト。呼ばれたことを確かめるのに使う。
    """
    calls: list[str] = []
    original: Callable[[Any], Any] = app.state.inventory.brews
    app.state.inventory = dataclasses.replace(
        app.state.inventory,
        brews=lambda connection: FailAfterWrite(original(connection), method_name, calls),
    )
    return calls


@pytest.fixture
def db(database_url: str) -> Iterator[BrewDb]:
    with open_brew_db(database_url) as brew_db:
        yield brew_db


@pytest.fixture
def api(database_url: str) -> Iterator[Any]:
    del database_url  # DB に接続できなければスキップさせるためだけに使う
    with open_api() as app_client:
        yield app_client


def test_brew_is_rolled_back_when_request_fails_after_saving(db: BrewDb, api: Any):
    # 記録と在庫の書き込み（save_brew）のあとでリクエストが失敗したら、記録・明細・残量・
    # 開封日のどれも残らない。
    app, client = api
    user = db.user()
    tea = db.tea()
    opened = db.leaf_lot(
        user, tea, remaining_g="4", grams_per_cup="2.5", opened_on=date(2026, 12, 1)
    )
    unopened = db.leaf_lot(
        user,
        tea,
        remaining_g="50",
        total_g="50",
        grams_per_cup="2.5",
        purchased_on=date(2026, 11, 1),
    )
    calls = _fail_after(app, "save_brew")
    as_user(app, user)

    response = client.post(f"/v1/teas/{tea}/brews", json={"cups": 2})

    assert calls == ["save_brew"]
    assert response.status_code == 500
    assert db.brews(user) == []
    assert db.lot(opened)["remaining_g"] == Decimal("4")
    assert db.lot(unopened)["remaining_g"] == Decimal("50")
    assert db.lot(unopened)["opened_on"] is None


def test_cancel_is_rolled_back_when_request_fails_after_saving(db: BrewDb, api: Any):
    # 取り消しの書き込み（save_cancellation）のあとでリクエストが失敗したら、canceled_at も
    # 残量の戻しも残らない（記録は有効なまま、在庫は減ったまま）。
    app, client = api
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1))
    as_user(app, user)
    created = client.post(f"/v1/teas/{tea}/brews", json={"cups": 2})
    assert created.status_code == 201
    brew_id = UUID(created.json()["brew"]["id"])
    calls = _fail_after(app, "save_cancellation")

    response = client.delete(f"/v1/brews/{brew_id}")

    assert calls == ["save_cancellation"]
    assert response.status_code == 500
    [brew] = db.brews(user)
    assert brew["canceled_at"] is None
    assert db.lot(lot)["remaining_count"] == 3


def test_brew_and_cancel_are_committed_when_request_succeeds(db: BrewDb, api: Any):
    # 失敗しなければ、淹れた記録・取り消しのどちらも、API とは別の接続から見える（commit 済み）。
    app, client = api
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1))
    as_user(app, user)

    created = client.post(f"/v1/teas/{tea}/brews", json={"cups": 2})

    assert created.status_code == 201
    assert db.lot(lot)["remaining_count"] == 3
    [brew] = db.brews(user)
    assert brew["canceled_at"] is None

    canceled = client.delete(f"/v1/brews/{brew['id']}")

    assert canceled.status_code == 200
    assert db.lot(lot)["remaining_count"] == 5
    [brew] = db.brews(user)
    assert brew["canceled_at"] is not None
