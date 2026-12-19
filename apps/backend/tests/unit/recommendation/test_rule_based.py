"""AI を使わない仮のおすすめ（recommend）のテスト。

まだない domain の型は、テストの中（_lot・_recommend など）で import する。
未実装の間も収集エラーで全体が止まらず、このファイルのテストだけが失敗するようにするため。
"""

from datetime import date
from typing import Any
from uuid import UUID

import pytest

TODAY = date(2026, 12, 19)
TEA_A = UUID("00000000-0000-4000-8000-0000000000a1")
TEA_B = UUID("00000000-0000-4000-8000-0000000000b1")
TEA_C = UUID("00000000-0000-4000-8000-0000000000c1")

MOOD_TYPES = {
    "refreshing": "ダージリン",
    "relaxing": "ディンブラ",
    "energizing": "ウバ",
    "leisurely": "キャンディ",
    "elegant": "アールグレイ",
    "adventurous": "ラプサン・スーチョン",
}


def _lot(
    tea_id: UUID = TEA_A,
    *,
    name: str = "テスト紅茶",
    opened_on: date | None = None,
    remaining_cups: int | None = 10,
    brew_temp_c: int | None = None,
    brew_time_sec: int | None = None,
) -> Any:
    """在庫1件（おすすめの入力）を作る。"""
    from server.modules.recommendation.domain.rule_based import StockedLot

    return StockedLot(
        tea_id=tea_id,
        tea_name=name,
        opened_on=opened_on,
        remaining_cups=remaining_cups,
        brew_temp_c=brew_temp_c,
        brew_time_sec=brew_time_sec,
    )


def _conditions(mood: str = "refreshing", temperature: str = "hot", milk: str = "no_milk") -> Any:
    """提案し直すときの条件を作る。"""
    from server.modules.recommendation.domain.rule_based import Conditions

    return Conditions(mood=mood, temperature=temperature, milk=milk)


def _recommend(lots: list[Any], conditions: Any = None, today: date = TODAY) -> list[Any]:
    from server.modules.recommendation.domain.rule_based import recommend

    return recommend(lots, today, conditions)


def _days_ago(days: int) -> date:
    return date.fromordinal(TODAY.toordinal() - days)


# ---- 件数と並び ----


# 在庫からの候補（最大2件）を先に、在庫にない候補（1件）を最後に並べる。
def test_returns_two_in_stock_then_one_out_of_stock() -> None:
    lots = [
        _lot(TEA_A, name="A", opened_on=_days_ago(10)),
        _lot(TEA_B, name="B", opened_on=_days_ago(5)),
        _lot(TEA_C, name="C", opened_on=_days_ago(1)),
    ]

    items = _recommend(lots)

    assert [item.in_stock for item in items] == [True, True, False]
    assert items[2].tea_id is None


# 在庫がなければ、在庫にない候補の1件だけを返す。
def test_empty_stock_returns_only_out_of_stock() -> None:
    items = _recommend([])

    assert len(items) == 1
    assert items[0].in_stock is False
    assert items[0].tea_id is None


# 開封から日が経ったもの（古い順）を先にし、未開封はそのあと。
# 同じ条件なら残り杯数が少ないものを先にする。
def test_orders_by_opened_days_then_remaining_cups() -> None:
    lots = [
        _lot(TEA_A, name="未開封で残り少ない", opened_on=None, remaining_cups=2),
        _lot(TEA_B, name="40日前に開封", opened_on=_days_ago(40), remaining_cups=10),
        _lot(TEA_C, name="5日前に開封", opened_on=_days_ago(5), remaining_cups=1),
    ]

    items = _recommend(lots)

    assert [item.tea_id for item in items if item.in_stock] == [TEA_B, TEA_C]


# 未開封どうしは、残り杯数が少ないものを先にする。残り杯数が分からないものは最後。
def test_unopened_orders_by_remaining_cups_unknown_last() -> None:
    lots = [
        _lot(TEA_A, name="不明", remaining_cups=None),
        _lot(TEA_B, name="5杯", remaining_cups=5),
        _lot(TEA_C, name="3杯", remaining_cups=3),
    ]

    items = _recommend(lots)

    assert [item.tea_id for item in items if item.in_stock] == [TEA_C, TEA_B]


# 残り0杯の在庫は候補にしない。
def test_skips_lots_with_no_cups_left() -> None:
    items = _recommend([_lot(TEA_A, remaining_cups=0)])

    assert [item.in_stock for item in items] == [False]


# 同じ茶葉の在庫が複数あっても候補は1件にまとめ、残り杯数は合計、開封日は古いほうを使う。
def test_merges_lots_of_same_tea() -> None:
    lots = [
        _lot(TEA_A, name="ダージリン", opened_on=None, remaining_cups=1),
        _lot(TEA_A, name="ダージリン", opened_on=_days_ago(3), remaining_cups=1),
        _lot(TEA_B, name="アッサム", opened_on=None, remaining_cups=1),
    ]

    items = _recommend(lots)

    in_stock = [item for item in items if item.in_stock]
    assert [item.tea_id for item in in_stock] == [TEA_A, TEA_B]
    assert "残り2杯" in in_stock[0].reason


# ---- 理由 ----


# 開封から30日以上なら、開封からの日数を理由に書く。
def test_reason_mentions_days_since_opened() -> None:
    items = _recommend([_lot(opened_on=_days_ago(40), remaining_cups=10)])

    assert "開封から40日" in items[0].reason


# 残り3杯以下なら、残り杯数を理由に書く。
def test_reason_mentions_few_cups_left() -> None:
    items = _recommend([_lot(remaining_cups=2)])

    assert "残り2杯" in items[0].reason


# 条件を選んだときは、気分の言葉を理由に入れる。
@pytest.mark.parametrize(
    ("mood", "label"),
    [
        ("refreshing", "すっきり"),
        ("relaxing", "ほっと"),
        ("energizing", "シャキッ"),
        ("leisurely", "のんびり"),
        ("elegant", "華やか"),
        ("adventurous", "冒険"),
    ],
)
def test_reason_includes_mood_label(mood: str, label: str) -> None:
    items = _recommend([_lot()], _conditions(mood=mood))

    assert all(label in item.reason for item in items)


# ---- 在庫にない候補 ----


# ミルクありならアッサム、アイスならニルギリ、それ以外は気分に合う種類を出す。
@pytest.mark.parametrize(
    ("conditions", "expected"),
    [
        ({"milk": "with_milk"}, "アッサム"),
        ({"milk": "with_milk", "temperature": "iced"}, "アッサム"),
        ({"temperature": "iced"}, "ニルギリ"),
        *[({"mood": mood}, name) for mood, name in MOOD_TYPES.items()],
    ],
)
def test_out_of_stock_type_follows_conditions(conditions: dict[str, str], expected: str) -> None:
    items = _recommend([], _conditions(**conditions))

    assert items[-1].name == expected


# 在庫の茶葉名に含まれる種類は避けて、次の種類を出す。
def test_out_of_stock_avoids_types_in_stock() -> None:
    items = _recommend([_lot(name="アッサム CTC")], _conditions(milk="with_milk"))

    assert items[-1].in_stock is False
    assert items[-1].name == "ウバ"


# 条件がないときは日付で決まり、同じ日なら同じ種類を出す。
def test_out_of_stock_without_conditions_is_stable_within_a_day() -> None:
    first = _recommend([])
    second = _recommend([])

    assert first[-1].name == second[-1].name
    assert first[-1].name != ""


# ---- 飲み方と淹れ方 ----


# 飲み方は条件から作る。条件がなければホット・ストレート。
@pytest.mark.parametrize(
    ("conditions", "expected"),
    [
        (None, "ホット・ストレート"),
        ({"temperature": "hot", "milk": "no_milk"}, "ホット・ストレート"),
        ({"temperature": "hot", "milk": "with_milk"}, "ホット・ミルクティー"),
        ({"temperature": "iced", "milk": "no_milk"}, "アイス・ストレート"),
        ({"temperature": "iced", "milk": "with_milk"}, "アイス・ミルクティー"),
    ],
)
def test_drink_follows_conditions(conditions: dict[str, str] | None, expected: str) -> None:
    items = _recommend([_lot()], None if conditions is None else _conditions(**conditions))

    assert all(item.drink == expected for item in items)


# 在庫の茶葉は、茶葉の温度と時間で淹れ方を書く。分からなければ熱湯で3分。
@pytest.mark.parametrize(
    ("temp", "seconds", "expected"),
    [
        (90, 150, "90℃で2分30秒"),
        (None, 240, "熱湯で4分"),
        (None, None, "熱湯で3分"),
    ],
)
def test_brew_uses_tea_temperature_and_time(
    temp: int | None, seconds: int | None, expected: str
) -> None:
    items = _recommend([_lot(brew_temp_c=temp, brew_time_sec=seconds)])

    assert items[0].brew == expected


# アイスのときは、淹れ方に氷で冷やすことを書く。在庫にない候補にも淹れ方を付ける。
def test_brew_mentions_ice_when_iced() -> None:
    items = _recommend([_lot()], _conditions(temperature="iced"))

    assert all("氷" in item.brew for item in items)
    assert items[-1].brew != ""
