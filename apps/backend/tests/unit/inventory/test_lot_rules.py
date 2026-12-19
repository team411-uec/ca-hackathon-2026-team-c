"""在庫（inventory_lots）の追加・変更・残り杯数の純粋な関数のテスト（#36）。

まだない domain の関数は、テストの中で import する。
未実装の間も収集エラーで全体が止まらず、このファイルのテストだけが失敗するようにするため。
"""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID

import pytest
from hypothesis import given
from hypothesis import strategies as st

TEA_ID = UUID(int=10)
LOT_ID = UUID(int=20)


def _leaf_lot(
    *,
    total_g: str = "100",
    remaining_g: str = "30",
    grams_per_cup: str | None = "3",
):
    """リーフの在庫を作る。"""
    from server.modules.inventory.domain.lot import Lot

    return Lot(
        id=LOT_ID,
        tea_id=TEA_ID,
        tea_name="ダージリン",
        form="leaf",
        total_g=Decimal(total_g),
        remaining_g=Decimal(remaining_g),
        grams_per_cup=None if grams_per_cup is None else Decimal(grams_per_cup),
        total_count=None,
        remaining_count=None,
        container="can",
        purchased_on=None,
        opened_on=None,
        finished=False,
        created_at=datetime(2026, 12, 1, tzinfo=UTC),
    )


def _teabag_lot(*, total_count: int = 20, remaining_count: int = 12):
    """ティーバッグの在庫を作る。"""
    from server.modules.inventory.domain.lot import Lot

    return Lot(
        id=LOT_ID,
        tea_id=TEA_ID,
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
        created_at=datetime(2026, 12, 1, tzinfo=UTC),
    )


# ---- 残り杯数 ----


# spec の例: 残り30g・1杯3gのリーフは10杯。
def test_remaining_cups_of_leaf_matches_spec_example() -> None:
    from server.modules.inventory.domain.lot import remaining_cups_of

    assert remaining_cups_of(_leaf_lot(remaining_g="30", grams_per_cup="3")) == 10


# spec の例: 1杯分を2.5gに変えると、残り30gのままで12杯になる。
def test_remaining_cups_of_leaf_follows_grams_per_cup_change() -> None:
    from server.modules.inventory.domain.lot import remaining_cups_of

    assert remaining_cups_of(_leaf_lot(remaining_g="30", grams_per_cup="2.5")) == 12


# 1杯分の使用量が未設定のリーフは、杯数を出せないので None を返す。
def test_remaining_cups_of_leaf_without_grams_per_cup_is_none() -> None:
    from server.modules.inventory.domain.lot import remaining_cups_of

    assert remaining_cups_of(_leaf_lot(grams_per_cup=None)) is None


# ティーバッグは杯数に置き換えない（個数で見せる）ので None を返す。
def test_remaining_cups_of_teabag_is_none() -> None:
    from server.modules.inventory.domain.lot import remaining_cups_of

    assert remaining_cups_of(_teabag_lot()) is None


# ---- 在庫の追加（POST /lots の中身） ----


# リーフは「全体量 × 残りの割合」を残量(g)にして、1杯分の使用量と一緒に持つ。
def test_build_new_leaf_lot_converts_ratio_to_grams() -> None:
    from server.modules.inventory.domain.lot import NewLotRequest, build_new_lot

    new_lot = build_new_lot(
        "leaf",
        NewLotRequest(
            tea_id=TEA_ID,
            total_g=Decimal("50"),
            remaining_ratio=Decimal("0.60"),
            grams_per_cup=Decimal("3"),
            container="can",
            purchased_on=date(2026, 12, 1),
        ),
    )

    assert new_lot.tea_id == TEA_ID
    assert new_lot.total_g == Decimal("50")
    assert new_lot.remaining_g == Decimal("30")
    assert new_lot.grams_per_cup == Decimal("3")
    assert new_lot.total_count is None
    assert new_lot.remaining_count is None
    assert new_lot.container == "can"
    assert new_lot.purchased_on == date(2026, 12, 1)
    assert new_lot.opened_on is None


# ティーバッグは入力した個数を、全体の個数と残りの個数の両方にする。
def test_build_new_teabag_lot_uses_count_for_total_and_remaining() -> None:
    from server.modules.inventory.domain.lot import NewLotRequest, build_new_lot

    new_lot = build_new_lot("teabag", NewLotRequest(tea_id=TEA_ID, count=20))

    assert new_lot.total_count == 20
    assert new_lot.remaining_count == 20
    assert new_lot.total_g is None
    assert new_lot.remaining_g is None
    assert new_lot.grams_per_cup is None


# リーフで全体量・残りの割合・1杯分の使用量のどれかが欠けていたら拒否する。
@pytest.mark.parametrize(
    "missing",
    ["total_g", "remaining_ratio", "grams_per_cup"],
)
def test_build_new_leaf_lot_rejects_missing_required_field(missing: str) -> None:
    from server.modules.inventory.domain.lot import (
        InvalidLotInput,
        NewLotRequest,
        build_new_lot,
    )

    values: dict[str, Decimal | None] = {
        "total_g": Decimal("50"),
        "remaining_ratio": Decimal("1"),
        "grams_per_cup": Decimal("3"),
    }
    values[missing] = None

    with pytest.raises(InvalidLotInput):
        build_new_lot("leaf", replace(NewLotRequest(tea_id=TEA_ID), **values))


# ティーバッグで個数がなければ拒否する。
def test_build_new_teabag_lot_rejects_missing_count() -> None:
    from server.modules.inventory.domain.lot import (
        InvalidLotInput,
        NewLotRequest,
        build_new_lot,
    )

    with pytest.raises(InvalidLotInput):
        build_new_lot("teabag", NewLotRequest(tea_id=TEA_ID))


# リーフの茶葉に個数を送ったら、形態と合わないので拒否する。
def test_build_new_leaf_lot_rejects_count() -> None:
    from server.modules.inventory.domain.lot import (
        InvalidLotInput,
        NewLotRequest,
        build_new_lot,
    )

    with pytest.raises(InvalidLotInput):
        build_new_lot(
            "leaf",
            NewLotRequest(
                tea_id=TEA_ID,
                count=10,
                total_g=Decimal("50"),
                remaining_ratio=Decimal("1"),
                grams_per_cup=Decimal("3"),
            ),
        )


# ティーバッグの茶葉に g の項目を送ったら、形態と合わないので拒否する。
@pytest.mark.parametrize("field", ["total_g", "remaining_ratio", "grams_per_cup"])
def test_build_new_teabag_lot_rejects_leaf_fields(field: str) -> None:
    from server.modules.inventory.domain.lot import (
        InvalidLotInput,
        NewLotRequest,
        build_new_lot,
    )

    values: dict[str, Decimal] = {field: Decimal("1")}
    with pytest.raises(InvalidLotInput):
        build_new_lot("teabag", replace(NewLotRequest(tea_id=TEA_ID, count=10), **values))


# 生成した全体量と割合(0〜100%)で追加すると、残量は 0 以上・全体量以下で、全体量 × 割合に等しい。
@given(
    total_g=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    percent=st.integers(min_value=0, max_value=100),
)
def test_build_new_leaf_lot_remaining_is_within_total(total_g: Decimal, percent: int) -> None:
    from server.modules.inventory.domain.lot import NewLotRequest, build_new_lot

    ratio = Decimal(percent) / 100
    new_lot = build_new_lot(
        "leaf",
        NewLotRequest(
            tea_id=TEA_ID, total_g=total_g, remaining_ratio=ratio, grams_per_cup=Decimal("3")
        ),
    )

    assert new_lot.remaining_g is not None
    assert Decimal(0) <= new_lot.remaining_g <= total_g
    assert new_lot.remaining_g * 100 == total_g * percent


# ---- 在庫の変更（PATCH /lots/{lot_id} の中身） ----


# リーフの残りの割合を変えると、残量(g)を「全体量 × 割合」で計算し直す。
def test_apply_lot_patch_recomputes_remaining_grams_from_ratio() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    updated = apply_lot_patch(_leaf_lot(total_g="100"), LotPatch(remaining_ratio=Decimal("0.25")))

    assert updated.remaining_g == Decimal("25")
    assert updated.total_g == Decimal("100")


# 1杯分の使用量だけを変えても、残量(g)は変わらない（spec「在庫・残量管理」）。
def test_apply_lot_patch_grams_per_cup_keeps_remaining_grams() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    updated = apply_lot_patch(
        _leaf_lot(remaining_g="30", grams_per_cup="3"),
        LotPatch(grams_per_cup=Decimal("2.5")),
    )

    assert updated.remaining_g == Decimal("30")
    assert updated.grams_per_cup == Decimal("2.5")


# 保存容器と開封日を変えられ、送っていない項目はそのまま残る。
def test_apply_lot_patch_changes_container_and_opened_on_only() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    lot = _leaf_lot()
    updated = apply_lot_patch(lot, LotPatch(container="zip_bag", opened_on=date(2026, 12, 10)))

    assert updated.container == "zip_bag"
    assert updated.opened_on == date(2026, 12, 10)
    assert updated.remaining_g == lot.remaining_g
    assert updated.grams_per_cup == lot.grams_per_cup
    assert updated.id == lot.id


# 保存容器・開封日を消す指定をすると未設定（None）に戻り、ほかの項目はそのまま残る。
def test_apply_lot_patch_clears_container_and_opened_on() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    lot = replace(_leaf_lot(), opened_on=date(2026, 12, 10))
    updated = apply_lot_patch(lot, LotPatch(clear_container=True, clear_opened_on=True))

    assert updated.container is None
    assert updated.opened_on is None
    assert updated.remaining_g == lot.remaining_g
    assert updated.grams_per_cup == lot.grams_per_cup


# 保存容器だけを消す指定をしたら、開封日は残る。
def test_apply_lot_patch_clears_container_only() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    lot = replace(_leaf_lot(), opened_on=date(2026, 12, 10))
    updated = apply_lot_patch(lot, LotPatch(clear_container=True))

    assert updated.container is None
    assert updated.opened_on == date(2026, 12, 10)


# ティーバッグの個数を変えると、残りの個数がその値になる。
def test_apply_lot_patch_sets_teabag_remaining_count() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    updated = apply_lot_patch(_teabag_lot(total_count=20, remaining_count=12), LotPatch(count=5))

    assert updated.remaining_count == 5
    assert updated.total_count == 20


# 仮の判断: 全体の個数より多い個数にしたら、全体の個数も同じ値に増やす。
# DB の制約（remaining_count ≤ total_count）を保つため。
def test_apply_lot_patch_raises_total_count_when_count_exceeds_it() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    updated = apply_lot_patch(_teabag_lot(total_count=20, remaining_count=12), LotPatch(count=25))

    assert updated.remaining_count == 25
    assert updated.total_count == 25


# 飲み切り（finished=True）を送ると finished になり、残量・個数などほかの値はそのまま残る。
# リーフでもティーバッグでも同じ。
@pytest.mark.parametrize("form", ["leaf", "teabag"])
def test_apply_lot_patch_finished_marks_lot_finished(form: str) -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    lot = _leaf_lot() if form == "leaf" else _teabag_lot()
    updated = apply_lot_patch(lot, LotPatch(finished=True))

    assert updated.finished is True
    assert updated == replace(lot, finished=True)


# finished を送らない変更では、finished は変わらない（飲み切っていないまま）。
def test_apply_lot_patch_without_finished_keeps_it_unchanged() -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    updated = apply_lot_patch(_leaf_lot(), LotPatch(container="box"))

    assert updated.finished is False


# リーフの在庫に個数を送ったら、形態と合わないので拒否する。
def test_apply_lot_patch_rejects_count_for_leaf() -> None:
    from server.modules.inventory.domain.lot import InvalidLotInput, LotPatch, apply_lot_patch

    with pytest.raises(InvalidLotInput):
        apply_lot_patch(_leaf_lot(), LotPatch(count=3))


# ティーバッグの在庫に残りの割合・1杯分の使用量を送ったら、形態と合わないので拒否する。
@pytest.mark.parametrize(
    "patch_values",
    [{"remaining_ratio": Decimal("0.5")}, {"grams_per_cup": Decimal("3")}],
)
def test_apply_lot_patch_rejects_leaf_fields_for_teabag(patch_values: dict[str, Decimal]) -> None:
    from server.modules.inventory.domain.lot import InvalidLotInput, LotPatch, apply_lot_patch

    with pytest.raises(InvalidLotInput):
        apply_lot_patch(_teabag_lot(), replace(LotPatch(), **patch_values))


# 生成した割合で変更しても、残量は 0 以上・全体量以下に収まり、1杯分の使用量は変わらない。
@given(percent=st.integers(min_value=0, max_value=100))
def test_apply_lot_patch_ratio_keeps_remaining_within_total(percent: int) -> None:
    from server.modules.inventory.domain.lot import LotPatch, apply_lot_patch

    lot = _leaf_lot(total_g="80", remaining_g="10", grams_per_cup="3")
    updated = apply_lot_patch(lot, LotPatch(remaining_ratio=Decimal(percent) / 100))

    assert updated.remaining_g is not None
    assert Decimal(0) <= updated.remaining_g <= Decimal("80")
    assert updated.grams_per_cup == lot.grams_per_cup
