from datetime import UTC, date, datetime
from uuid import UUID

from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.brew_lot import BrewLot
from server.modules.inventory.domain.brew_lot_opening import get_lot_opening_dates

REGISTERED_AT = datetime(2026, 12, 1, tzinfo=UTC)
BREWED_ON = date(2026, 12, 17)


def test_only_consumed_unopened_lots_receive_opening_dates():
    # 消費した未開封の在庫2件にだけ開封日を付け、開封済みと未消費の在庫は除く。
    already_open = BrewLot(UUID(int=1), date(2026, 12, 2), None, REGISTERED_AT)
    first = BrewLot(UUID(int=2), None, date(2026, 12, 1), REGISTERED_AT)
    second = BrewLot(UUID(int=3), None, None, REGISTERED_AT)
    unused = BrewLot(UUID(int=4), None, None, REGISTERED_AT)

    assert get_lot_opening_dates(
        (already_open, first, second, unused),
        {already_open.id, first.id, second.id},
        BREWED_ON,
    ) == {first.id: BREWED_ON, second.id: BREWED_ON}


def test_no_lots_or_no_consumption_returns_no_opening_dates():
    # 在庫が0件の場合も、在庫があって消費が0件の場合も開封日は付かない。
    lot = BrewLot(UUID(int=1), None, None, REGISTERED_AT)

    assert get_lot_opening_dates((), set(), BREWED_ON) == {}
    assert get_lot_opening_dates((lot,), set(), BREWED_ON) == {}


def test_single_known_consumed_lot_receives_opening_date():
    # 在庫が1件で、その在庫を消費した場合は開封日を付ける。
    lot = BrewLot(UUID(int=1), None, None, REGISTERED_AT)

    assert get_lot_opening_dates((lot,), {lot.id}, BREWED_ON) == {lot.id: BREWED_ON}


def test_consumed_lot_id_is_ignored_when_lots_are_empty():
    # 在庫が空なら、消費したIDを渡しても更新対象はない。
    assert get_lot_opening_dates((), {UUID(int=1)}, BREWED_ON) == {}


def test_unknown_consumed_lot_id_is_ignored_among_known_ids():
    # 在庫一覧にないIDが混ざっていても、一致する在庫には開封日を付ける。
    lot = BrewLot(UUID(int=1), None, None, REGISTERED_AT)

    assert get_lot_opening_dates((lot,), {lot.id, UUID(int=2)}, BREWED_ON) == {
        lot.id: BREWED_ON,
    }


@given(
    lot_states=st.lists(st.tuples(st.booleans(), st.booleans()), max_size=12),
    brewed_on=st.dates(min_value=BREWED_ON),
)
def test_opening_dates_follow_consumption_and_opening_state(lot_states, brewed_on):
    # 在庫件数や淹れた日が変わっても、消費した未開封の在庫だけにその日を付ける。
    lots = []
    consumed_lot_ids = set()
    expected = {}
    for number, (opened, consumed) in enumerate(lot_states, start=1):
        lot_id = UUID(int=number)
        opened_on = date(2026, 12, 2) if opened else None
        lots.append(BrewLot(lot_id, opened_on, None, REGISTERED_AT))
        if consumed:
            consumed_lot_ids.add(lot_id)
            if not opened:
                expected[lot_id] = brewed_on

    assert get_lot_opening_dates(lots, consumed_lot_ids, brewed_on) == expected
