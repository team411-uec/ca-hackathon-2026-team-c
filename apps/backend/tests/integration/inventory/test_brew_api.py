"""淹れる API（#39）の統合テスト：POST /v1/teas/{tea_id}/brews、DELETE /v1/brews/{brew_id}、
GET /v1/tips/random。

本物の組み立て（create_app）と本物の DB を使い、認証だけを差し替える。
DB の状態は、API とは別の接続から読んで確かめる（= commit されたことも確かめる）。
"""

from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest

from tests.integration.inventory.brew_db import BrewDb, as_user, open_api, open_brew_db, today_jst

pytestmark = pytest.mark.integration


@pytest.fixture
def db(database_url: str) -> Iterator[BrewDb]:
    with open_brew_db(database_url) as brew_db:
        yield brew_db


def _brew(app_client: Any, user_id: UUID, tea_id: UUID, cups: Any) -> Any:
    """そのユーザーで POST /v1/teas/{tea_id}/brews を呼ぶ。"""
    app, client = app_client
    as_user(app, user_id)
    return client.post(f"/v1/teas/{tea_id}/brews", json={"cups": cups})


def _cancel(app_client: Any, user_id: UUID, brew_id: UUID | str) -> Any:
    """そのユーザーで DELETE /v1/brews/{brew_id} を呼ぶ。"""
    app, client = app_client
    as_user(app, user_id)
    return client.delete(f"/v1/brews/{brew_id}")


@pytest.fixture
def api(database_url: str) -> Iterator[Any]:
    del database_url  # DB に接続できなければスキップさせるためだけに使う
    with open_api() as app_client:
        yield app_client


def _lots_by_id(body: dict[str, Any]) -> dict[UUID, dict[str, Any]]:
    """レスポンスの lots を在庫 ID で引けるようにする。"""
    return {UUID(lot["id"]): lot for lot in body["lots"]}


def _decimal(value: Any) -> Decimal:
    """JSON の数値・文字列のどちらで返ってきても Decimal にそろえる。"""
    return Decimal(str(value))


# ---------------------------------------------------------------------------
# POST /v1/teas/{tea_id}/brews：減らす在庫の順番と量
# ---------------------------------------------------------------------------


def test_brew_leaf_consumes_oldest_opened_lot_first_and_keeps_unopened_lot(db: BrewDb, api: Any):
    # 開封済みの在庫が2つと未開封が1つあるとき、開封日の古い開封済みから減らし、
    # 足りない分を次の開封済みから減らす。未開封の在庫には触らない。
    # 1杯分の量は、並べた先頭の在庫の grams_per_cup（2.5g）を使う（#107 が決まるまでの仮）。
    user = db.user()
    tea = db.tea()
    older = db.leaf_lot(
        user, tea, remaining_g="4", grams_per_cup="2.5", opened_on=date(2026, 12, 1)
    )
    newer = db.leaf_lot(
        user, tea, remaining_g="20", grams_per_cup="2.5", opened_on=date(2026, 12, 10)
    )
    unopened = db.leaf_lot(
        user, tea, remaining_g="50", total_g="50", grams_per_cup="3", purchased_on=date(2026, 11, 1)
    )

    response = _brew(api, user, tea, 2)

    assert response.status_code == 201
    assert db.lot(older)["remaining_g"] == Decimal("0")
    assert db.lot(newer)["remaining_g"] == Decimal("19")
    assert db.lot(unopened)["remaining_g"] == Decimal("50")
    assert db.lot(unopened)["opened_on"] is None
    [brew] = db.brews(user)
    assert brew["tea_id"] == tea
    assert brew["cups"] == 2
    assert brew["consumed_g"] == Decimal("5")
    assert brew["consumed_count"] is None
    assert brew["canceled_at"] is None
    assert db.brew_lots(brew["id"]) == {
        older: (Decimal("4"), None),
        newer: (Decimal("1"), None),
    }


def test_brew_leaf_opens_unopened_lots_in_purchase_order_with_today(db: BrewDb, api: Any):
    # 未開封の在庫しかないときは購入日の古い順に減らし、減らした在庫にだけ今日（日本時間）を
    # 開封日として入れる。減らさなかった未開封の在庫は未開封のまま。
    user = db.user()
    tea = db.tea()
    first = db.leaf_lot(
        user, tea, remaining_g="3", total_g="50", grams_per_cup="3", purchased_on=date(2026, 11, 1)
    )
    second = db.leaf_lot(
        user, tea, remaining_g="50", total_g="50", grams_per_cup="3", purchased_on=date(2026, 12, 1)
    )
    untouched = db.leaf_lot(
        user,
        tea,
        remaining_g="50",
        total_g="50",
        grams_per_cup="3",
        purchased_on=date(2026, 12, 15),
    )
    before = today_jst()

    response = _brew(api, user, tea, 2)

    after = today_jst()
    assert response.status_code == 201
    assert db.lot(first)["remaining_g"] == Decimal("0")
    assert db.lot(second)["remaining_g"] == Decimal("47")
    assert db.lot(untouched)["remaining_g"] == Decimal("50")
    assert db.lot(first)["opened_on"] in {before, after}
    assert db.lot(second)["opened_on"] in {before, after}
    assert db.lot(untouched)["opened_on"] is None


def test_brew_leaf_uses_tea_recommended_grams_when_lot_has_none(db: BrewDb, api: Any):
    # 在庫に1杯分の量がないときは、茶葉の推奨の1杯分の量（3g）で減らす（#124）。
    user = db.user()
    tea = db.tea(leaf_g_per_cup="3")
    lot = db.leaf_lot(user, tea, remaining_g="20", grams_per_cup=None, opened_on=date(2026, 12, 1))

    response = _brew(api, user, tea, 2)

    assert response.status_code == 201
    assert db.lot(lot)["remaining_g"] == Decimal("14")
    [brew] = db.brews(user)
    assert brew["consumed_g"] == Decimal("6")


def test_brew_leaf_returns_409_when_grams_per_cup_is_unknown(db: BrewDb, api: Any):
    # 在庫にも茶葉の推奨にも1杯分の量がなければ、減らす量が決まらないので
    # 409 にし、何も変えない（#124）。
    user = db.user()
    tea = db.tea(leaf_g_per_cup=None)
    lot = db.leaf_lot(user, tea, remaining_g="20", grams_per_cup=None, opened_on=date(2026, 12, 1))

    response = _brew(api, user, tea, 1)

    assert response.status_code == 409
    assert db.lot(lot)["remaining_g"] == Decimal("20")
    assert db.brews(user) == []


def test_brew_leaf_takes_grams_per_cup_from_first_lot_with_stock(db: BrewDb, api: Any):
    # 減らす順で先頭の在庫が空（0g）なら、その在庫の1杯分の量は使わず、
    # 残量のある次の在庫の値（5g）を使う（#124）。
    user = db.user()
    tea = db.tea()
    empty = db.leaf_lot(user, tea, remaining_g="0", grams_per_cup="1", opened_on=date(2026, 12, 1))
    stocked = db.leaf_lot(
        user, tea, remaining_g="20", grams_per_cup="5", opened_on=date(2026, 12, 10)
    )

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert db.lot(empty)["remaining_g"] == Decimal("0")
    assert db.lot(stocked)["remaining_g"] == Decimal("15")


def test_brew_teabag_consumes_one_piece_per_cup_across_lots(db: BrewDb, api: Any):
    # ティーバッグは1杯につき1個を減らし、開封済み→未開封の順に在庫をまたいで減らす。
    # 記録には個数（consumed_count）だけが入り、g（consumed_g）は空になる。
    user = db.user()
    tea = db.tea(form="teabag")
    opened = db.teabag_lot(user, tea, remaining_count=1, opened_on=date(2026, 12, 1))
    unopened = db.teabag_lot(user, tea, remaining_count=10, purchased_on=date(2026, 11, 1))
    before = today_jst()

    response = _brew(api, user, tea, 3)

    after = today_jst()
    assert response.status_code == 201
    assert db.lot(opened)["remaining_count"] == 0
    assert db.lot(unopened)["remaining_count"] == 8
    assert db.lot(unopened)["opened_on"] in {before, after}
    [brew] = db.brews(user)
    assert brew["cups"] == 3
    assert brew["consumed_count"] == 3
    assert brew["consumed_g"] is None
    assert db.brew_lots(brew["id"]) == {opened: (None, 1), unopened: (None, 2)}


def test_brew_accepts_one_cup_that_uses_up_the_last_piece(db: BrewDb, api: Any):
    # 杯数の下限1杯は受け付け、残り1個の在庫をちょうど0にできる（在庫を使い切る境界）。
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=1, opened_on=date(2026, 12, 1))

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert db.lot(lot)["remaining_count"] == 0
    assert db.lot(lot)["finished"] is False


def test_brew_skips_finished_lots(db: BrewDb, api: Any):
    # 飲み切った（finished）在庫は、残量があっても減らす対象にしない。
    user = db.user()
    tea = db.tea(form="teabag")
    finished = db.teabag_lot(
        user, tea, remaining_count=5, opened_on=date(2026, 11, 1), finished=True
    )
    active = db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1))

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert db.lot(finished)["remaining_count"] == 5
    assert db.lot(active)["remaining_count"] == 4


def test_brew_does_not_touch_other_users_lots_of_the_same_shared_tea(db: BrewDb, api: Any):
    # 共有の茶葉を2人が持っているとき、淹れた本人の在庫だけを減らす。
    me = db.user()
    other = db.user()
    tea = db.tea(form="teabag")
    mine = db.teabag_lot(me, tea, remaining_count=5, opened_on=date(2026, 12, 10))
    theirs = db.teabag_lot(other, tea, remaining_count=5, opened_on=date(2026, 12, 1))

    response = _brew(api, me, tea, 1)

    assert response.status_code == 201
    assert db.lot(mine)["remaining_count"] == 4
    assert db.lot(theirs)["remaining_count"] == 5
    assert db.brews(other) == []


# ---------------------------------------------------------------------------
# POST /v1/teas/{tea_id}/brews：エラー
# ---------------------------------------------------------------------------


def test_brew_returns_409_and_changes_nothing_when_stock_is_short(db: BrewDb, api: Any):
    # 在庫の合計が必要量に1杯分足りないときは 409 を返し、在庫も記録も変えない。
    # （4g の在庫で 1杯2.5g × 2杯 = 5g は淹れられない）
    user = db.user()
    tea = db.tea()
    lot = db.leaf_lot(user, tea, remaining_g="4", grams_per_cup="2.5", opened_on=date(2026, 12, 1))

    response = _brew(api, user, tea, 2)

    assert response.status_code == 409
    assert db.lot(lot)["remaining_g"] == Decimal("4")
    assert db.brews(user) == []


def test_brew_returns_409_when_user_has_no_lot_of_the_tea(db: BrewDb, api: Any):
    # 共有の茶葉でも、本人の在庫が1つもなければ 409（他人の在庫があっても同じ）。
    me = db.user()
    other = db.user()
    tea = db.tea(form="teabag")
    theirs = db.teabag_lot(other, tea, remaining_count=5)

    response = _brew(api, me, tea, 1)

    assert response.status_code == 409
    assert db.lot(theirs)["remaining_count"] == 5
    assert db.brews(me) == []


def test_brew_returns_409_when_only_finished_lots_remain(db: BrewDb, api: Any):
    # 残っている在庫がすべて finished なら、淹れられる在庫がないので 409。
    user = db.user()
    tea = db.tea(form="teabag")
    db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1), finished=True)

    response = _brew(api, user, tea, 1)

    assert response.status_code == 409
    assert db.brews(user) == []


def test_brew_returns_404_for_unknown_tea(db: BrewDb, api: Any):
    # 存在しない茶葉 ID には 404 を返す。同じユーザーでも、ある茶葉なら淹れられる
    # （ルートがないことによる 404 と区別するため、成功する側も確かめる）。
    user = db.user()
    tea = db.tea(form="teabag")
    db.teabag_lot(user, tea, remaining_count=5)

    response = _brew(api, user, uuid4(), 1)

    assert response.status_code == 404
    assert db.brews(user) == []
    assert _brew(api, user, tea, 1).status_code == 201


def test_brew_returns_404_for_other_users_private_tea(db: BrewDb, api: Any):
    # 他人が手入力で作った専用の茶葉は、存在しない扱いで 404。持ち主の在庫も変えない。
    me = db.user()
    owner = db.user()
    tea = db.tea(owner=owner, form="teabag")
    theirs = db.teabag_lot(owner, tea, remaining_count=5)

    response = _brew(api, me, tea, 1)

    assert response.status_code == 404
    assert db.lot(theirs)["remaining_count"] == 5
    assert db.brews(me) == []
    # 持ち主本人なら同じ茶葉を淹れられる（404 は「他人だから」であることを確かめる）
    assert _brew(api, owner, tea, 1).status_code == 201
    assert db.lot(theirs)["remaining_count"] == 4


def test_brew_works_for_own_private_tea(db: BrewDb, api: Any):
    # 自分で作った専用の茶葉は淹れられる。
    user = db.user()
    tea = db.tea(owner=user, form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=2)

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert db.lot(lot)["remaining_count"] == 1


# ---------------------------------------------------------------------------
# POST /v1/teas/{tea_id}/brews：レスポンス
# ---------------------------------------------------------------------------


def test_brew_response_contains_record_changed_lots_tea_and_tip(db: BrewDb, api: Any):
    # レスポンスに、追加した記録・減らした在庫のあとの残量・茶葉情報・承認済みの tips 1件を含める。
    user = db.user()
    tea = db.tea(
        name="ダージリン テスト",
        flavor_name="マスカテル",
        origin_country="インド",
        origin_region="ダージリン",
    )
    lot = db.leaf_lot(user, tea, remaining_g="10", grams_per_cup="2.5", opened_on=date(2026, 12, 1))
    other = db.leaf_lot(
        user, tea, remaining_g="10", grams_per_cup="2.5", opened_on=date(2026, 12, 9)
    )

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    body = response.json()
    [brew] = db.brews(user)
    assert UUID(body["brew"]["id"]) == brew["id"]
    assert UUID(body["brew"]["tea_id"]) == tea
    assert body["brew"]["cups"] == 1
    assert _decimal(body["brew"]["consumed_g"]) == Decimal("2.5")
    assert body["brew"]["consumed_count"] is None
    assert body["brew"]["brewed_at"]
    # lots には、この記録で減らした在庫だけを、減らしたあとの残量で入れる
    lots = _lots_by_id(body)
    assert set(lots) == {lot}
    assert _decimal(lots[lot]["remaining_g"]) == Decimal("7.5")
    assert lots[lot]["remaining_count"] is None
    assert lots[lot]["opened_on"] == "2026-12-01"
    assert other not in lots
    assert UUID(body["tea"]["id"]) == tea
    assert body["tea"]["name"] == "ダージリン テスト"
    assert body["tea"]["form"] == "leaf"
    assert body["tea"]["flavor_name"] == "マスカテル"
    assert body["tea"]["origin_country"] == "インド"
    assert body["tea"]["origin_region"] == "ダージリン"
    approved = db.approved_tips()
    assert body["tip"] is not None
    assert approved[UUID(body["tip"]["id"])] == body["tip"]["body"]


def test_brew_time_uses_own_note_before_tea_recommendation(db: BrewDb, api: Any):
    # 蒸らし時間は、自分用メモ（brew_time_sec）があればそれを、茶葉の推奨より優先して返す。
    user = db.user()
    tea = db.tea(form="teabag", brew_time_sec=180)
    db.note(user, tea, "brew_time_sec", "200")
    db.teabag_lot(user, tea, remaining_count=3)

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert response.json()["brew_time_sec"] == 200


def test_brew_time_ignores_other_users_note(db: BrewDb, api: Any):
    # 他人の自分用メモは使わず、茶葉の推奨の蒸らし時間を返す。
    me = db.user()
    other = db.user()
    tea = db.tea(form="teabag", brew_time_sec=180)
    db.note(other, tea, "brew_time_sec", "240")
    db.teabag_lot(me, tea, remaining_count=3)

    response = _brew(api, me, tea, 1)

    assert response.status_code == 201
    assert response.json()["brew_time_sec"] == 180


def test_brew_time_is_null_when_neither_note_nor_recommendation_exists(db: BrewDb, api: Any):
    # 自分用メモも茶葉の推奨もなければ、蒸らし時間は null（アプリ側で初期値を決める）。
    user = db.user()
    tea = db.tea(form="teabag", brew_time_sec=None)
    db.teabag_lot(user, tea, remaining_count=3)

    response = _brew(api, user, tea, 1)

    assert response.status_code == 201
    assert response.json()["brew_time_sec"] is None


# ---------------------------------------------------------------------------
# DELETE /v1/brews/{brew_id}
# ---------------------------------------------------------------------------


def test_cancel_restores_lots_and_marks_brew_canceled(db: BrewDb, api: Any):
    # 取り消すと、記録した在庫ごとの量を戻し、記録は消さずに canceled_at を入れる。
    # レスポンスには戻したあとの残量を入れる。
    user = db.user()
    tea = db.tea()
    older = db.leaf_lot(
        user, tea, remaining_g="4", grams_per_cup="2.5", opened_on=date(2026, 12, 1)
    )
    newer = db.leaf_lot(
        user, tea, remaining_g="20", grams_per_cup="2.5", opened_on=date(2026, 12, 10)
    )
    brew_id = UUID(_brew(api, user, tea, 2).json()["brew"]["id"])

    response = _cancel(api, user, brew_id)

    assert response.status_code == 200
    assert db.lot(older)["remaining_g"] == Decimal("4")
    assert db.lot(newer)["remaining_g"] == Decimal("20")
    [brew] = db.brews(user)
    assert brew["id"] == brew_id
    assert brew["canceled_at"] is not None
    # 記録の明細は残す（消費の履歴として使うため）
    assert set(db.brew_lots(brew_id)) == {older, newer}
    body = response.json()
    assert UUID(body["brew_id"]) == brew_id
    assert body["canceled_at"]
    lots = _lots_by_id(body)
    assert set(lots) == {older, newer}
    assert _decimal(lots[older]["remaining_g"]) == Decimal("4")
    assert _decimal(lots[newer]["remaining_g"]) == Decimal("20")


def test_cancel_teabag_restores_counts(db: BrewDb, api: Any):
    # ティーバッグの記録を取り消すと、在庫ごとに減らした個数を戻す。
    user = db.user()
    tea = db.tea(form="teabag")
    opened = db.teabag_lot(user, tea, remaining_count=1, opened_on=date(2026, 12, 1))
    unopened = db.teabag_lot(user, tea, remaining_count=10, purchased_on=date(2026, 11, 1))
    brew_id = _brew(api, user, tea, 3).json()["brew"]["id"]

    response = _cancel(api, user, brew_id)

    assert response.status_code == 200
    assert db.lot(opened)["remaining_count"] == 1
    assert db.lot(unopened)["remaining_count"] == 10


def test_cancel_twice_returns_409_and_does_not_restore_again(db: BrewDb, api: Any):
    # 取り消し済みの記録をもう一度取り消すと 409 を返し、残量を二重に戻さない。
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1))
    brew_id = _brew(api, user, tea, 2).json()["brew"]["id"]
    assert _cancel(api, user, brew_id).status_code == 200

    response = _cancel(api, user, brew_id)

    assert response.status_code == 409
    assert db.lot(lot)["remaining_count"] == 5


def test_cancel_other_users_brew_returns_404_and_changes_nothing(db: BrewDb, api: Any):
    # 他人の記録は存在しない扱いで 404。記録も在庫も変えない。
    owner = db.user()
    me = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(owner, tea, remaining_count=5, opened_on=date(2026, 12, 1))
    brew_id = _brew(api, owner, tea, 2).json()["brew"]["id"]

    response = _cancel(api, me, brew_id)

    assert response.status_code == 404
    assert db.lot(lot)["remaining_count"] == 3
    [brew] = db.brews(owner)
    assert brew["canceled_at"] is None


def test_cancel_unknown_brew_returns_404(db: BrewDb, api: Any):
    # 存在しない記録 ID には 404 を返し、本人のほかの記録には触らない。
    # 本人の記録なら取り消せる（ルートがないことによる 404 と区別するため、成功する側も確かめる）。
    user = db.user()
    tea = db.tea(form="teabag")
    db.teabag_lot(user, tea, remaining_count=5)
    created = _brew(api, user, tea, 1)
    assert created.status_code == 201

    response = _cancel(api, user, uuid4())

    assert response.status_code == 404
    [brew] = db.brews(user)
    assert brew["canceled_at"] is None
    assert _cancel(api, user, created.json()["brew"]["id"]).status_code == 200


def test_cancel_caps_restored_count_at_total(db: BrewDb, api: Any):
    # 淹れたあとにスライダーで残量を全体量まで直していたら、取り消しても全体量を超えて戻さない。
    # （全体10・残り10 → 2杯で8 → 10に直す → 取り消しても10。DB の制約 remaining <= total を守る）
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=10, total_count=10, opened_on=date(2026, 12, 1))
    brew_id = _brew(api, user, tea, 2).json()["brew"]["id"]
    db.set_lot_remaining_count(lot, 10)

    response = _cancel(api, user, brew_id)

    assert response.status_code == 200
    assert db.lot(lot)["remaining_count"] == 10
    [brew] = db.brews(user)
    assert brew["canceled_at"] is not None


def test_cancel_caps_restored_grams_at_total(db: BrewDb, api: Any):
    # リーフでも、戻した結果が全体量を超える分は戻さない（全体量でちょうど止める）。
    user = db.user()
    tea = db.tea()
    lot = db.leaf_lot(
        user,
        tea,
        remaining_g="50",
        total_g="50",
        grams_per_cup="2.5",
        opened_on=date(2026, 12, 1),
    )
    brew_id = _brew(api, user, tea, 2).json()["brew"]["id"]
    db.set_lot_remaining_g(lot, "48")

    response = _cancel(api, user, brew_id)

    assert response.status_code == 200
    assert db.lot(lot)["remaining_g"] == Decimal("50")


def test_cancel_after_lot_was_deleted_only_marks_brew_canceled(db: BrewDb, api: Any):
    # 淹れたあとに在庫を消していた（brew_log_lots も一緒に消えた）ときは、戻す先がないので
    # 記録に canceled_at だけを入れて取り消しを通す。
    user = db.user()
    tea = db.tea(form="teabag")
    lot = db.teabag_lot(user, tea, remaining_count=5, opened_on=date(2026, 12, 1))
    brew_id = _brew(api, user, tea, 1).json()["brew"]["id"]
    db.delete_lot(lot)

    response = _cancel(api, user, brew_id)

    assert response.status_code == 200
    assert response.json()["lots"] == []
    [brew] = db.brews(user)
    assert brew["canceled_at"] is not None


# ---------------------------------------------------------------------------
# GET /v1/tips/random
# ---------------------------------------------------------------------------


def test_random_tip_returns_one_approved_tip(db: BrewDb, api: Any):
    # 承認済みの tips から1件を、id と本文で返す（シードに承認済みが50件ある）。
    user = db.user()
    app, client = api
    as_user(app, user)

    response = client.get("/v1/tips/random")

    assert response.status_code == 200
    body = response.json()
    approved = db.approved_tips()
    assert approved[UUID(body["id"])] == body["body"]
