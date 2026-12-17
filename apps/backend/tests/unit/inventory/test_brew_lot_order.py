from datetime import UTC, date, datetime
from uuid import UUID

from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.brew_lot import BrewLot
from server.modules.inventory.domain.brew_lot_order import sort_lots_for_brew


def make_lot(lot_id, registered_day, *, opened_day=None, purchased_day=None, registered_hour=0):
    return BrewLot(
        id=UUID(int=lot_id),
        opened_on=date(2026, 12, opened_day) if opened_day is not None else None,
        purchased_on=date(2026, 12, purchased_day) if purchased_day is not None else None,
        created_at=datetime(2026, 12, registered_day, registered_hour, tzinfo=UTC),
    )


def test_opened_lots_come_first_then_lots_are_ordered_by_their_relevant_dates():
    # 開封済みは開封日、未開封は購入日で並び、開封済みが常に先になる。
    opened_early = make_lot(1, 8, opened_day=10, purchased_day=7)
    opened_late = make_lot(2, 6, opened_day=12, purchased_day=5)
    unopened_early = make_lot(3, 9, purchased_day=1)
    unopened_late = make_lot(4, 7, purchased_day=3)
    lots = (unopened_late, opened_late, unopened_early, opened_early)

    assert sort_lots_for_brew(lots) == [opened_early, opened_late, unopened_early, unopened_late]


def test_opened_lots_with_no_purchase_dates_are_sorted_by_opening_date():
    # 購入日が空欄でも、開封済みの在庫は開封日が古い順に並ぶ。
    opened_early = make_lot(1, 8, opened_day=10)
    opened_late = make_lot(2, 6, opened_day=12)

    assert sort_lots_for_brew([opened_late, opened_early]) == [opened_early, opened_late]


def test_lots_with_neither_date_are_sorted_by_registration_time():
    # 開封日も購入日も空欄の在庫は、登録が早い順に並ぶ。
    registered_early = make_lot(1, 4)
    registered_late = make_lot(2, 6)

    assert sort_lots_for_brew([registered_late, registered_early]) == [
        registered_early,
        registered_late,
    ]


@given(st.permutations((1, 2, 3)))
def test_equal_opening_dates_are_sorted_by_registration_time(lot_ids):
    # 開封日が同じ在庫は、入力順にかかわらず登録が早い順になる。
    lots = [make_lot(lot_id, lot_id, opened_day=10) for lot_id in lot_ids]

    assert [lot.id for lot in sort_lots_for_brew(lots)] == [
        UUID(int=1),
        UUID(int=2),
        UUID(int=3),
    ]


def test_missing_purchase_date_uses_registration_date():
    # 購入日が空欄なら登録日で比較し、比較する日が同じなら登録が早い方を優先する。
    purchased_early = make_lot(1, 8, purchased_day=2)
    missing_early = make_lot(2, 4)
    purchased_same_day = make_lot(3, 9, purchased_day=4)
    missing_late = make_lot(4, 6)
    lots = [missing_late, purchased_same_day, missing_early, purchased_early]

    assert sort_lots_for_brew(lots) == [
        purchased_early,
        missing_early,
        purchased_same_day,
        missing_late,
    ]


def test_no_lots_returns_empty_list():
    # 在庫がなければ、消費順も空になる。
    assert sort_lots_for_brew(()) == []


def test_single_lot_returns_new_list():
    # 在庫が1件なら、その在庫だけを含む新しいリストを返す。
    lot = make_lot(1, 4)
    lots = [lot]
    ordered = sort_lots_for_brew(lots)

    assert ordered == [lot]
    assert ordered is not lots


def test_missing_purchase_date_compares_with_adjacent_purchase_dates():
    # 登録日の前日・同日・翌日の購入日と比較し、同日なら登録が早い方を先にする。
    before = make_lot(1, 8, purchased_day=3)
    same_day_earlier_registration = make_lot(2, 4, purchased_day=4)
    missing = make_lot(3, 4, registered_hour=12)
    same_day_later_registration = make_lot(4, 7, purchased_day=4)
    after = make_lot(5, 8, purchased_day=5)
    lots = (after, missing, same_day_later_registration, before, same_day_earlier_registration)

    assert sort_lots_for_brew(lots) == [
        before,
        same_day_earlier_registration,
        missing,
        same_day_later_registration,
        after,
    ]


def test_equal_comparison_dates_and_registration_times_are_sorted_by_id():
    # 比較日も登録日時も同じなら、入力順によらず在庫IDの昇順に並ぶ。
    missing = make_lot(1, 4)
    purchased = make_lot(2, 4, purchased_day=4)

    assert sort_lots_for_brew([purchased, missing]) == [missing, purchased]
    assert sort_lots_for_brew([missing, purchased]) == [missing, purchased]
