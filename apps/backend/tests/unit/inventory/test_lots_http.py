"""/v1/lots の HTTP のテスト（#36）。DB の代わりに偽の LotRepository を使う。

まだない domain の型は、テストの中（_leaf_lot・_teabag_lot）で import する。
未実装の間も収集エラーで全体が止まらず、このファイルのテストだけが失敗するようにするため。
"""

import asyncio
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
from tests.fakes.inventory_lots import FakeLotRepository

USER_A = UUID("00000000-0000-4000-8000-00000000000a")
USER_B = UUID("00000000-0000-4000-8000-00000000000b")
LEAF_TEA = UUID("00000000-0000-4000-8000-000000000101")
TEABAG_TEA = UUID("00000000-0000-4000-8000-000000000102")
B_PRIVATE_TEA = UUID("00000000-0000-4000-8000-000000000103")
A_PRIVATE_TEA = UUID("00000000-0000-4000-8000-000000000104")
MISSING = UUID("00000000-0000-4000-8000-0000000000ff")


@dataclass
class LotsApi:
    """テストから使う、クライアント・偽の repository・ログイン中のユーザーの組。"""

    app: FastAPI
    client: TestClient
    repository: FakeLotRepository
    current_user: dict[str, UUID] = field(default_factory=dict)

    def login_as(self, user_id: UUID) -> None:
        """以後のリクエストを、指定したユーザーとして送る。"""
        self.current_user["id"] = user_id


@pytest.fixture
def api() -> Iterator[LotsApi]:
    """認証・DB・inventory のアダプタを偽物に差し替えたクライアントを作る。"""
    test_app = create_app()
    repository = FakeLotRepository()
    repository.put_tea(LEAF_TEA, form="leaf", name="ダージリン")
    repository.put_tea(TEABAG_TEA, form="teabag", name="アールグレイ")
    repository.put_tea(B_PRIVATE_TEA, form="leaf", name="Bさん専用", owner=USER_B)
    repository.put_tea(A_PRIVATE_TEA, form="teabag", name="Aさん専用", owner=USER_A)
    current_user = {"id": USER_A}

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: current_user["id"]
    # InventoryAdapters に #39 などでフィールドが増えても壊れないよう、lots だけを持つ一式を渡す
    test_app.dependency_overrides[inventory_http.get_adapters] = lambda: SimpleNamespace(
        lots=lambda _connection: repository
    )

    with TestClient(
        test_app, backend_options={"loop_factory": asyncio.SelectorEventLoop}
    ) as client:
        yield LotsApi(app=test_app, client=client, repository=repository, current_user=current_user)


def _leaf_lot(
    lot_id: UUID,
    *,
    total_g: str = "100",
    remaining_g: str = "30",
    grams_per_cup: str | None = "3",
    finished: bool = False,
) -> Any:
    """ダージリン（リーフ）の在庫を作る。"""
    from server.modules.inventory.domain.lot import Lot

    return Lot(
        id=lot_id,
        tea_id=LEAF_TEA,
        tea_name="ダージリン",
        form="leaf",
        total_g=Decimal(total_g),
        remaining_g=Decimal(remaining_g),
        grams_per_cup=None if grams_per_cup is None else Decimal(grams_per_cup),
        total_count=None,
        remaining_count=None,
        container="can",
        purchased_on=date(2026, 11, 1),
        opened_on=date(2026, 11, 2),
        finished=finished,
        created_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def _teabag_lot(lot_id: UUID, *, total_count: int = 20, remaining_count: int = 12) -> Any:
    """アールグレイ（ティーバッグ）の在庫を作る。"""
    from server.modules.inventory.domain.lot import Lot

    return Lot(
        id=lot_id,
        tea_id=TEABAG_TEA,
        tea_name="アールグレイ",
        form="teabag",
        total_g=None,
        remaining_g=None,
        grams_per_cup=None,
        total_count=total_count,
        remaining_count=remaining_count,
        container="box",
        purchased_on=None,
        opened_on=None,
        finished=False,
        created_at=datetime(2026, 11, 1, tzinfo=UTC),
    )


def _dec(value: object) -> Decimal:
    """JSON の number であることを確かめてから、Decimal で比べられるようにする。

    g の値（total_g・remaining_g・grams_per_cup）は文字列ではなく JSON の数値で返す。
    """
    assert isinstance(value, int | float), f"JSON の数値ではない: {value!r}"
    assert not isinstance(value, bool)
    return Decimal(str(value))


LEAF_BODY: dict[str, object] = {
    "tea_id": str(LEAF_TEA),
    "total_g": 50,
    "remaining_ratio": 0.6,
    "grams_per_cup": 3,
    "container": "can",
}
TEABAG_BODY: dict[str, object] = {"tea_id": str(TEABAG_TEA), "count": 20, "container": "box"}


# ---- GET /v1/lots ----


# リーフの在庫は、残り30g・1杯3gから残り杯数10杯を返す（spec の例）。
def test_list_lots_returns_leaf_remaining_cups(api: LotsApi) -> None:
    lot_id = UUID(int=1)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id, remaining_g="30", grams_per_cup="3"))

    response = api.client.get("/v1/lots")

    assert response.status_code == 200
    [item] = response.json()
    assert item["id"] == str(lot_id)
    assert item["tea_id"] == str(LEAF_TEA)
    assert item["tea_name"] == "ダージリン"
    assert item["form"] == "leaf"
    assert _dec(item["total_g"]) == Decimal("100")
    assert _dec(item["remaining_g"]) == Decimal("30")
    assert _dec(item["grams_per_cup"]) == Decimal("3")
    assert item["remaining_cups"] == 10
    assert item["total_count"] is None
    assert item["remaining_count"] is None
    assert item["container"] == "can"
    assert item["purchased_on"] == "2026-11-01"
    assert item["opened_on"] == "2026-11-02"


# g の値（全体量・残量・1杯分の使用量）は、文字列ではなく JSON の数値で返す。
# 小数（2.5g）も数値のまま返す。
def test_list_lots_returns_grams_as_json_numbers(api: LotsApi) -> None:
    api.repository.put_lot(
        USER_A, _leaf_lot(UUID(int=8), total_g="50", remaining_g="30", grams_per_cup="2.5")
    )

    [item] = api.client.get("/v1/lots").json()

    for key in ("total_g", "remaining_g", "grams_per_cup"):
        assert isinstance(item[key], int | float), f"{key} が JSON の数値ではない: {item[key]!r}"
    assert (item["total_g"], item["remaining_g"], item["grams_per_cup"]) == (50, 30, 2.5)


# ティーバッグの在庫は、杯数に置き換えず残り個数を返す。
def test_list_lots_returns_teabag_remaining_count(api: LotsApi) -> None:
    api.repository.put_lot(USER_A, _teabag_lot(UUID(int=2), total_count=20, remaining_count=12))

    [item] = api.client.get("/v1/lots").json()

    assert item["form"] == "teabag"
    assert item["total_count"] == 20
    assert item["remaining_count"] == 12
    assert item["remaining_cups"] is None
    assert item["total_g"] is None
    assert item["remaining_g"] is None


# 1杯分の使用量が未設定のリーフは、残り杯数を null にする。
def test_list_lots_leaf_without_grams_per_cup_has_null_cups(api: LotsApi) -> None:
    api.repository.put_lot(USER_A, _leaf_lot(UUID(int=3), grams_per_cup=None))

    [item] = api.client.get("/v1/lots").json()

    assert item["remaining_cups"] is None


# 他人の在庫と、飲み切った（finished）在庫は一覧に出さない。
def test_list_lots_excludes_other_users_and_finished_lots(api: LotsApi) -> None:
    mine = UUID(int=4)
    api.repository.put_lot(USER_A, _leaf_lot(mine))
    api.repository.put_lot(USER_A, _leaf_lot(UUID(int=5), finished=True))
    api.repository.put_lot(USER_B, _leaf_lot(UUID(int=6)))

    items = api.client.get("/v1/lots").json()

    assert [item["id"] for item in items] == [str(mine)]


# MVP では在庫切れ予想日（spec で一覧に出さない）と劣化の目安（#96 で未仕様）は null を返す。
def test_list_lots_returns_null_for_out_of_scope_fields(api: LotsApi) -> None:
    api.repository.put_lot(USER_A, _leaf_lot(UUID(int=7)))

    [item] = api.client.get("/v1/lots").json()

    assert item["expected_empty_on"] is None
    assert item["deterioration_warning"] is None


# 在庫がなければ空の配列を返す。
def test_list_lots_returns_empty_list(api: LotsApi) -> None:
    response = api.client.get("/v1/lots")

    assert response.status_code == 200
    assert response.json() == []


# Authorization ヘッダーがなければ 401 にする。
def test_list_lots_requires_authentication(api: LotsApi) -> None:
    del api.app.dependency_overrides[get_current_user_id]

    response = api.client.get("/v1/lots")

    assert response.status_code == 401


# ---- POST /v1/lots ----


# リーフは「全体量 × 残りの割合」で残量(g)を求めて保存し、残り杯数を返す。
# 50g × 0.6 = 30g、1杯3gで10杯。
def test_add_leaf_lot(api: LotsApi) -> None:
    response = api.client.post("/v1/lots", json={**LEAF_BODY, "purchased_on": "2026-12-01"})

    assert response.status_code == 201
    body = response.json()
    assert body["tea_id"] == str(LEAF_TEA)
    assert body["form"] == "leaf"
    assert _dec(body["total_g"]) == Decimal("50")
    assert _dec(body["remaining_g"]) == Decimal("30")
    assert _dec(body["grams_per_cup"]) == Decimal("3")
    assert body["remaining_cups"] == 10
    assert body["container"] == "can"
    assert body["purchased_on"] == "2026-12-01"
    assert body["finished"] is False
    [(owner, saved)] = api.repository.lots.values()
    assert owner == USER_A
    assert str(saved.id) == body["id"]
    assert saved.remaining_g == Decimal("30")


# ティーバッグは送った個数を、全体の個数と残りの個数にする。
def test_add_teabag_lot(api: LotsApi) -> None:
    response = api.client.post("/v1/lots", json=TEABAG_BODY)

    assert response.status_code == 201
    body = response.json()
    assert body["form"] == "teabag"
    assert body["total_count"] == 20
    assert body["remaining_count"] == 20
    assert body["remaining_cups"] is None


# 自分専用の茶葉には在庫を追加できる。
def test_add_lot_to_own_private_tea(api: LotsApi) -> None:
    response = api.client.post("/v1/lots", json={"tea_id": str(A_PRIVATE_TEA), "count": 5})

    assert response.status_code == 201


# 存在しない茶葉・他人専用の茶葉には追加できず、どちらも 404 にする（存在しない扱い）。
@pytest.mark.parametrize("tea_id", [MISSING, B_PRIVATE_TEA])
def test_add_lot_to_unknown_or_others_private_tea_is_404(api: LotsApi, tea_id: UUID) -> None:
    body = {**LEAF_BODY, "tea_id": str(tea_id)}
    # 経路がないことによる 404 と区別するため、見える茶葉への追加は通ることを先に確かめる
    assert api.client.post("/v1/lots", json=LEAF_BODY).status_code == 201

    response = api.client.post("/v1/lots", json=body)

    assert response.status_code == 404
    assert len(api.repository.lots) == 1


# リーフで全体量・残りの割合・1杯分の使用量のどれかが欠けていたら 422。
@pytest.mark.parametrize("missing", ["total_g", "remaining_ratio", "grams_per_cup"])
def test_add_leaf_lot_requires_leaf_fields(api: LotsApi, missing: str) -> None:
    body = {key: value for key, value in LEAF_BODY.items() if key != missing}

    response = api.client.post("/v1/lots", json=body)

    assert response.status_code == 422
    assert api.repository.lots == {}


# ティーバッグで個数がなければ 422。
def test_add_teabag_lot_requires_count(api: LotsApi) -> None:
    response = api.client.post("/v1/lots", json={"tea_id": str(TEABAG_TEA)})

    assert response.status_code == 422


# 茶葉の形態と合わない項目（リーフに個数、ティーバッグに g）を送ったら 422。
@pytest.mark.parametrize(
    "body",
    [
        {**LEAF_BODY, "count": 10},
        {**TEABAG_BODY, "total_g": 50},
        {**TEABAG_BODY, "remaining_ratio": 0.5},
        {**TEABAG_BODY, "grams_per_cup": 3},
    ],
)
def test_add_lot_rejects_fields_of_other_form(api: LotsApi, body: dict[str, object]) -> None:
    response = api.client.post("/v1/lots", json=body)

    assert response.status_code == 422
    assert api.repository.lots == {}


# 境界値: 残りの割合は 0 以上 1 以下、全体量と1杯分の使用量は 0 より大きい値だけを受ける。
@pytest.mark.parametrize(
    ("override", "expected_status"),
    [
        ({"remaining_ratio": -0.01}, 422),
        ({"remaining_ratio": 0}, 201),
        ({"remaining_ratio": 1}, 201),
        ({"remaining_ratio": 1.01}, 422),
        ({"total_g": 0}, 422),
        ({"total_g": 0.01}, 201),
        ({"total_g": -1}, 422),
        ({"grams_per_cup": 0}, 422),
        ({"grams_per_cup": 0.01}, 201),
    ],
)
def test_add_leaf_lot_boundaries(
    api: LotsApi, override: dict[str, object], expected_status: int
) -> None:
    response = api.client.post("/v1/lots", json={**LEAF_BODY, **override})

    assert response.status_code == expected_status


# 境界値: ティーバッグの個数は 1 以上だけを受ける（0 個の在庫は追加しない）。
# 個数の上限は DB の int 列に入る最大値（2**31 - 1）。超えたら 500 ではなく 422（#124）
@pytest.mark.parametrize(
    ("count", "expected_status"),
    [(-1, 422), (0, 422), (1, 201), (2**31 - 1, 201), (2**31, 422)],
)
def test_add_teabag_lot_count_boundaries(api: LotsApi, count: int, expected_status: int) -> None:
    response = api.client.post("/v1/lots", json={**TEABAG_BODY, "count": count})

    assert response.status_code == expected_status


# 保存容器は can / zip_bag / clip_bag / box / sachet のどれかだけを受ける。
@pytest.mark.parametrize(
    ("container", "expected_status"),
    [
        ("can", 201),
        ("zip_bag", 201),
        ("clip_bag", 201),
        ("box", 201),
        ("sachet", 201),
        ("jar", 422),
    ],
)
def test_add_lot_container_values(api: LotsApi, container: str, expected_status: int) -> None:
    response = api.client.post("/v1/lots", json={**TEABAG_BODY, "container": container})

    assert response.status_code == expected_status


# ---- PATCH /v1/lots/{lot_id} ----


# リーフの残りの割合を変えると、残量(g)を全体量から計算し直す（100g × 0.25 = 25g、3g で8杯）。
def test_patch_leaf_remaining_ratio(api: LotsApi) -> None:
    lot_id = UUID(int=11)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id, total_g="100", remaining_g="30"))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"remaining_ratio": 0.25})

    assert response.status_code == 200
    body = response.json()
    assert _dec(body["remaining_g"]) == Decimal("25")
    assert body["remaining_cups"] == 8
    assert api.repository.lots[lot_id][1].remaining_g == Decimal("25")


# 1杯分を2.5gに変えると、残り30gのままで残り杯数が12杯になる（spec の例）。
def test_patch_grams_per_cup_recomputes_cups(api: LotsApi) -> None:
    lot_id = UUID(int=12)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id, remaining_g="30", grams_per_cup="3"))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"grams_per_cup": 2.5})

    assert response.status_code == 200
    body = response.json()
    assert _dec(body["remaining_g"]) == Decimal("30")
    assert _dec(body["grams_per_cup"]) == Decimal("2.5")
    assert body["remaining_cups"] == 12


# ティーバッグの個数・保存容器・開封日を変えられる。
def test_patch_teabag_count_container_and_opened_on(api: LotsApi) -> None:
    lot_id = UUID(int=13)
    api.repository.put_lot(USER_A, _teabag_lot(lot_id, total_count=20, remaining_count=12))

    response = api.client.patch(
        f"/v1/lots/{lot_id}",
        json={"count": 5, "container": "sachet", "opened_on": "2026-12-10"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["remaining_count"] == 5
    assert body["container"] == "sachet"
    assert body["opened_on"] == "2026-12-10"
    saved = api.repository.lots[lot_id][1]
    assert saved.remaining_count == 5
    assert saved.container == "sachet"
    assert saved.opened_on == date(2026, 12, 10)


# 保存容器・開封日に null を送ると未設定に戻す（編集画面で消した値を保存できるように）。
def test_patch_null_clears_container_and_opened_on(api: LotsApi) -> None:
    lot_id = UUID(int=18)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"container": None, "opened_on": None})

    assert response.status_code == 200
    body = response.json()
    assert body["container"] is None
    assert body["opened_on"] is None
    saved = api.repository.lots[lot_id][1]
    assert saved.container is None
    assert saved.opened_on is None
    assert saved.remaining_g == Decimal("30")


# null を送った項目だけを消し、送らなかった項目は変えない。
def test_patch_null_clears_only_sent_field(api: LotsApi) -> None:
    lot_id = UUID(int=19)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"opened_on": None})

    assert response.status_code == 200
    saved = api.repository.lots[lot_id][1]
    assert saved.opened_on is None
    assert saved.container == "can"


# 保存容器・開封日を送らなければ、どちらも変えない。
def test_patch_without_container_and_opened_on_keeps_them(api: LotsApi) -> None:
    lot_id = UUID(int=20)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"remaining_ratio": 0.5})

    assert response.status_code == 200
    saved = api.repository.lots[lot_id][1]
    assert saved.container == "can"
    assert saved.opened_on == date(2026, 11, 2)


# 消せない項目（個数・残りの割合・1杯分の使用量・finished）に null を送ったら 422。
# 在庫は変えない。
@pytest.mark.parametrize(
    ("form", "field_name"),
    [
        ("teabag", "count"),
        ("leaf", "remaining_ratio"),
        ("leaf", "grams_per_cup"),
        ("leaf", "finished"),
    ],
)
def test_patch_null_on_required_field_is_422(api: LotsApi, form: str, field_name: str) -> None:
    lot_id = UUID(int=21)
    lot = _leaf_lot(lot_id) if form == "leaf" else _teabag_lot(lot_id)
    api.repository.put_lot(USER_A, lot)

    response = api.client.patch(f"/v1/lots/{lot_id}", json={field_name: None})

    assert response.status_code == 422
    assert api.repository.lots[lot_id][1] == lot


# 他人の在庫・存在しない在庫の変更は 404 にし、他人の在庫は変えない。
@pytest.mark.parametrize("target", ["others", "missing"])
def test_patch_lot_of_other_user_or_missing_is_404(api: LotsApi, target: str) -> None:
    others_lot = UUID(int=14)
    api.repository.put_lot(USER_B, _leaf_lot(others_lot, remaining_g="30"))
    lot_id = others_lot if target == "others" else MISSING

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"remaining_ratio": 0.1})

    assert response.status_code == 404
    assert api.repository.lots[others_lot][1].remaining_g == Decimal("30")


# 境界値: リーフの残りの割合は 0〜1、1杯分の使用量は 0 より大きい値だけを受ける。
@pytest.mark.parametrize(
    ("patch", "expected_status"),
    [
        ({"remaining_ratio": -0.01}, 422),
        ({"remaining_ratio": 0}, 200),
        ({"remaining_ratio": 1}, 200),
        ({"remaining_ratio": 1.01}, 422),
        ({"grams_per_cup": 0}, 422),
        ({"grams_per_cup": 0.01}, 200),
        ({"container": "jar"}, 422),
    ],
)
def test_patch_leaf_boundaries(
    api: LotsApi, patch: dict[str, object], expected_status: int
) -> None:
    lot_id = UUID(int=15)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id))

    response = api.client.patch(f"/v1/lots/{lot_id}", json=patch)

    assert response.status_code == expected_status


# 境界値: ティーバッグの個数は 0 以上を受ける（使い切った状態を手で直せるように 0 は許す）。
@pytest.mark.parametrize(
    ("count", "expected_status"),
    [(-1, 422), (0, 200), (1, 200), (2**31 - 1, 200), (2**31, 422)],
)
def test_patch_teabag_count_boundaries(api: LotsApi, count: int, expected_status: int) -> None:
    lot_id = UUID(int=16)
    api.repository.put_lot(USER_A, _teabag_lot(lot_id))

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"count": count})

    assert response.status_code == expected_status


# 在庫の形態と合わない項目（リーフに個数、ティーバッグに割合・1杯分）を送ったら 422。
@pytest.mark.parametrize(
    ("form", "patch"),
    [
        ("leaf", {"count": 3}),
        ("teabag", {"remaining_ratio": 0.5}),
        ("teabag", {"grams_per_cup": 3}),
    ],
)
def test_patch_rejects_fields_of_other_form(
    api: LotsApi, form: str, patch: dict[str, object]
) -> None:
    lot_id = UUID(int=17)
    lot = _leaf_lot(lot_id) if form == "leaf" else _teabag_lot(lot_id)
    api.repository.put_lot(USER_A, lot)

    response = api.client.patch(f"/v1/lots/{lot_id}", json=patch)

    assert response.status_code == 422
    assert api.repository.lots[lot_id][1] == lot


# 飲み切り: finished に true を送ると、行は残したまま finished にし、一覧に出なくなる。
# 残量などほかの値は変えない。
def test_patch_finished_true_keeps_row_and_hides_lot(api: LotsApi) -> None:
    lot_id = UUID(int=18)
    lot = _leaf_lot(lot_id, remaining_g="30")
    api.repository.put_lot(USER_A, lot)

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"finished": True})

    assert response.status_code == 200
    body = response.json()
    assert body["finished"] is True
    assert _dec(body["remaining_g"]) == Decimal("30")
    owner, saved = api.repository.lots[lot_id]
    assert owner == USER_A
    assert saved.finished is True
    assert saved.remaining_g == Decimal("30")
    assert api.client.get("/v1/lots").json() == []


# 飲み切りの取り消し（finished: false）はまだ決めていないので受け付けず 422 にし、在庫は変えない。
def test_patch_finished_false_is_rejected(api: LotsApi) -> None:
    lot_id = UUID(int=19)
    lot = _leaf_lot(lot_id, finished=True)
    api.repository.put_lot(USER_A, lot)

    response = api.client.patch(f"/v1/lots/{lot_id}", json={"finished": False})

    assert response.status_code == 422
    assert api.repository.lots[lot_id][1] == lot


# 他人の在庫を飲み切りにしようとしたら 404 にし、他人の在庫は finished にしない。
def test_patch_finished_of_other_user_is_404(api: LotsApi) -> None:
    others_lot = UUID(int=20)
    api.repository.put_lot(USER_B, _leaf_lot(others_lot))

    response = api.client.patch(f"/v1/lots/{others_lot}", json={"finished": True})

    assert response.status_code == 404
    assert api.repository.lots[others_lot][1].finished is False


# ---- DELETE /v1/lots/{lot_id} ----


# 誤登録の削除: 自分の在庫を消すと 204 を返し、行そのものを消す（finished にするのではない）。
def test_delete_lot_removes_row(api: LotsApi) -> None:
    lot_id = UUID(int=21)
    kept = UUID(int=24)
    api.repository.put_lot(USER_A, _leaf_lot(lot_id))
    api.repository.put_lot(USER_A, _teabag_lot(kept))

    response = api.client.delete(f"/v1/lots/{lot_id}")

    assert response.status_code == 204
    assert response.content == b""
    assert lot_id not in api.repository.lots
    assert [item["id"] for item in api.client.get("/v1/lots").json()] == [str(kept)]


# 他人の在庫・存在しない在庫の削除は 404 にし、他人の在庫は消さない。
@pytest.mark.parametrize("target", ["others", "missing"])
def test_delete_lot_of_other_user_or_missing_is_404(api: LotsApi, target: str) -> None:
    others_lot = UUID(int=22)
    lot = _leaf_lot(others_lot)
    api.repository.put_lot(USER_B, lot)
    lot_id = others_lot if target == "others" else MISSING

    response = api.client.delete(f"/v1/lots/{lot_id}")

    assert response.status_code == 404
    assert api.repository.lots[others_lot] == (USER_B, lot)


# 持ち主のユーザーとしてなら、同じ在庫を変更できる（404 がユーザーの取り違えでないことの確認）。
def test_owner_can_patch_lot_that_others_cannot(api: LotsApi) -> None:
    lot_id = UUID(int=23)
    api.repository.put_lot(USER_B, _teabag_lot(lot_id))

    assert api.client.patch(f"/v1/lots/{lot_id}", json={"count": 3}).status_code == 404
    api.login_as(USER_B)
    assert api.client.patch(f"/v1/lots/{lot_id}", json={"count": 3}).status_code == 200
