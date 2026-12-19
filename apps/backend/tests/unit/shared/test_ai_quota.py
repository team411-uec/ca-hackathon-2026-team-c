"""AI の回数上限（shared/ai_quota.py）のテスト（#16）。

まだない型と関数は、テストの中（_quota など）で import する。
未実装の間も収集エラーで全体が止まらず、このファイルのテストだけが失敗するようにするため。
"""

from collections import Counter
from collections.abc import Sequence
from datetime import date
from typing import Any
from uuid import UUID

import pytest

USER_A = UUID("00000000-0000-4000-8000-00000000000a")
USER_B = UUID("00000000-0000-4000-8000-00000000000b")
TODAY = date(2026, 12, 19)

CHAT_FEATURES = ["recommend_today", "recommend_refresh", "photo_read", "tea_completion"]


def _feature(name: str) -> Any:
    from server.shared.ai_quota import AiFeature

    return AiFeature(name)


def _decide(name: str, *, used_today: int, used_this_month: int) -> str:
    from server.shared.ai_quota import decide

    decision = decide(_feature(name), used_today=used_today, used_this_month=used_this_month)
    value = decision.value
    assert isinstance(value, str)
    return value


# ---- decide：1人1日の上限 ----


# 写真の読み取りは1人1日8回まで。7回使ったあとは使え、8回使ったあとは daily_limit。
@pytest.mark.parametrize(
    ("used_today", "expected"),
    [(0, "allowed"), (7, "allowed"), (8, "daily_limit"), (9, "daily_limit")],
)
def test_photo_read_daily_limit(used_today: int, expected: str) -> None:
    assert _decide("photo_read", used_today=used_today, used_this_month=0) == expected


# 今日のおすすめと提案し直しは、それぞれ1人1日1回まで。
@pytest.mark.parametrize("name", ["recommend_today", "recommend_refresh"])
@pytest.mark.parametrize(("used_today", "expected"), [(0, "allowed"), (1, "daily_limit")])
def test_recommend_daily_limit(name: str, used_today: int, expected: str) -> None:
    assert _decide(name, used_today=used_today, used_this_month=0) == expected


# 登録後の情報補完と説明文の埋め込みには、1日の上限がない。
@pytest.mark.parametrize("name", ["tea_completion", "text_embedding"])
def test_features_without_daily_limit(name: str) -> None:
    assert _decide(name, used_today=10_000, used_this_month=0) == "allowed"


# ---- decide：全ユーザー合計の月の上限 ----


# チャットを使う機能は、全ユーザー合計で月2,700回まで。2,699回なら使え、2,700回で monthly_limit。
@pytest.mark.parametrize("name", CHAT_FEATURES)
@pytest.mark.parametrize(
    ("used_this_month", "expected"), [(2699, "allowed"), (2700, "monthly_limit")]
)
def test_chat_monthly_limit(name: str, used_this_month: int, expected: str) -> None:
    assert _decide(name, used_today=0, used_this_month=used_this_month) == expected


# 埋め込みは、全ユーザー合計で月9,000回まで。
@pytest.mark.parametrize(
    ("used_this_month", "expected"),
    [(2700, "allowed"), (8999, "allowed"), (9000, "monthly_limit")],
)
def test_embedding_monthly_limit(used_this_month: int, expected: str) -> None:
    assert _decide("text_embedding", used_today=0, used_this_month=used_this_month) == expected


# 月の上限と1日の上限の両方に達していたら、月の上限（monthly_limit）を返す。
def test_monthly_limit_wins_over_daily_limit() -> None:
    assert _decide("photo_read", used_today=8, used_this_month=2700) == "monthly_limit"


# ---- 機能の種類と月の区切り ----


# 月の上限を数えるとき、チャットの機能どうし・埋め込みの機能どうしをまとめて数える。
def test_features_sharing_monthly_limit() -> None:
    from server.shared.ai_quota import features_sharing_monthly_limit

    chat = {feature.value for feature in features_sharing_monthly_limit(_feature("photo_read"))}
    embedding = {
        feature.value for feature in features_sharing_monthly_limit(_feature("text_embedding"))
    }

    assert chat == set(CHAT_FEATURES)
    assert embedding == {"text_embedding"}


# 月は暦の月で区切る（その月の1日から、次の月の1日の前まで）。年をまたぐ月も扱える。
@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 12, 19), (date(2026, 12, 1), date(2027, 1, 1))),
        (date(2026, 12, 1), (date(2026, 12, 1), date(2027, 1, 1))),
        (date(2027, 2, 28), (date(2027, 2, 1), date(2027, 3, 1))),
    ],
)
def test_month_bounds(day: date, expected: tuple[date, date]) -> None:
    from server.shared.ai_quota import month_bounds

    assert month_bounds(day) == expected


# ---- AiQuota.consume（偽の保存先を使う） ----


class FakeAiUsageStore:
    """ai_usage をメモリ上に持つ。キーは (user_id, feature, 日付)。"""

    def __init__(self) -> None:
        self.counts: Counter[tuple[UUID, str, date]] = Counter()

    async def count_today(self, user_id: UUID, feature: str, day: date) -> int:
        return self.counts[(user_id, feature, day)]

    async def count_month(self, features: Sequence[str], start: date, end: date) -> int:
        return sum(
            count
            for (_user, feature, day), count in self.counts.items()
            if feature in features and start <= day < end
        )

    async def increment(self, user_id: UUID, feature: str, day: date) -> None:
        self.counts[(user_id, feature, day)] += 1


def _quota(store: FakeAiUsageStore) -> Any:
    from server.shared.ai_quota import AiQuota

    return AiQuota(store)


async def _consume(store: FakeAiUsageStore, user_id: UUID, name: str, day: date = TODAY) -> str:
    decision = await _quota(store).consume(user_id, _feature(name), day)
    value = decision.value
    assert isinstance(value, str)
    return value


# 使えるときは、その人・その機能・その日の回数を1増やす。
async def test_consume_records_when_allowed() -> None:
    store = FakeAiUsageStore()

    assert await _consume(store, USER_A, "photo_read") == "allowed"

    assert store.counts == Counter({(USER_A, "photo_read", TODAY): 1})


# 1日の上限に達していたら daily_limit を返し、回数は増やさない。
async def test_consume_refuses_at_daily_limit_without_recording() -> None:
    store = FakeAiUsageStore()
    store.counts[(USER_A, "photo_read", TODAY)] = 8

    assert await _consume(store, USER_A, "photo_read") == "daily_limit"

    assert store.counts[(USER_A, "photo_read", TODAY)] == 8


# 1日の上限は人ごと。ほかの人が使っていても、自分は使える。
async def test_daily_limit_is_per_user() -> None:
    store = FakeAiUsageStore()
    store.counts[(USER_B, "photo_read", TODAY)] = 8

    assert await _consume(store, USER_A, "photo_read") == "allowed"


# 次の日になれば、1日の回数は0から数え直す。
async def test_daily_limit_resets_next_day() -> None:
    store = FakeAiUsageStore()
    store.counts[(USER_A, "recommend_refresh", TODAY)] = 1

    assert await _consume(store, USER_A, "recommend_refresh") == "daily_limit"
    assert await _consume(store, USER_A, "recommend_refresh", date(2026, 12, 20)) == "allowed"


# 月の上限は、全ユーザー・チャットの全機能の合計で数え、上限に達したら記録しない。
async def test_monthly_limit_sums_all_users_and_chat_features() -> None:
    store = FakeAiUsageStore()
    store.counts[(USER_A, "photo_read", date(2026, 12, 1))] = 2000
    store.counts[(USER_B, "tea_completion", date(2026, 12, 18))] = 699
    store.counts[(USER_B, "text_embedding", date(2026, 12, 18))] = 5000

    assert await _consume(store, USER_A, "recommend_today") == "allowed"
    assert await _consume(store, USER_B, "recommend_today") == "monthly_limit"

    assert store.counts[(USER_B, "recommend_today", TODAY)] == 0


# 月が変わると、月の合計は0から数え直す（前の月の回数は数えない）。
async def test_monthly_limit_resets_next_month() -> None:
    store = FakeAiUsageStore()
    store.counts[(USER_B, "photo_read", date(2026, 12, 31))] = 2700

    assert await _consume(store, USER_A, "photo_read", date(2026, 12, 31)) == "monthly_limit"
    assert await _consume(store, USER_A, "photo_read", date(2027, 1, 1)) == "allowed"
