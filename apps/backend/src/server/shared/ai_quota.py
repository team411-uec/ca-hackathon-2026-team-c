"""AI の回数上限（docs/spec.md の「さくらのAI Engineの制約と対応」、docs/backend.md）。

判定は純粋な関数（decide）に切り出し、AiQuota が ai_usage を読んで判定し、使えるときだけ記録する。
AI を使うアダプタは、呼ぶ前に AiQuota.consume を呼び、allowed のときだけ AI を呼ぶ。
"""

from collections.abc import Sequence
from datetime import date
from enum import StrEnum
from typing import Protocol
from uuid import UUID


class AiFeature(StrEnum):
    """AI を使う機能。値は ai_usage.feature に入れる文字列。"""

    RECOMMEND_TODAY = "recommend_today"
    RECOMMEND_REFRESH = "recommend_refresh"
    PHOTO_READ = "photo_read"
    TEA_COMPLETION = "tea_completion"
    TEXT_EMBEDDING = "text_embedding"


class QuotaDecision(StrEnum):
    """回数上限の判定の結果。"""

    ALLOWED = "allowed"
    # その人のその日の上限に達した（HTTP では 429）
    DAILY_LIMIT = "daily_limit"
    # 全ユーザー合計の月の上限に達した（その月は AI を止める）
    MONTHLY_LIMIT = "monthly_limit"


class _Kind(StrEnum):
    CHAT = "chat"
    EMBEDDING = "embedding"


# 1人1日の上限。ここにない機能には1日の上限がない
DAILY_LIMITS: dict[AiFeature, int] = {
    AiFeature.RECOMMEND_TODAY: 1,
    AiFeature.RECOMMEND_REFRESH: 1,
    AiFeature.PHOTO_READ: 8,
}

# 全ユーザー合計の月の上限（無償枠の9割、仮の値）
MONTHLY_LIMITS: dict[_Kind, int] = {_Kind.CHAT: 2700, _Kind.EMBEDDING: 9000}

_KINDS: dict[AiFeature, _Kind] = {
    AiFeature.RECOMMEND_TODAY: _Kind.CHAT,
    AiFeature.RECOMMEND_REFRESH: _Kind.CHAT,
    AiFeature.PHOTO_READ: _Kind.CHAT,
    AiFeature.TEA_COMPLETION: _Kind.CHAT,
    AiFeature.TEXT_EMBEDDING: _Kind.EMBEDDING,
}


def decide(feature: AiFeature, *, used_today: int, used_this_month: int) -> QuotaDecision:
    """使った回数から、もう1回使えるかを決める。

    Parameters
    ----------
    feature : AiFeature
        使おうとしている機能。
    used_today : int
        その人がその日にその機能を使った回数。
    used_this_month : int
        その月に、全ユーザーが同じ月の上限を分け合う機能を使った回数の合計。

    Returns
    -------
    QuotaDecision
        月の上限に達していれば MONTHLY_LIMIT（1日の上限より先に見る）、
        1日の上限に達していれば DAILY_LIMIT、どちらでもなければ ALLOWED。
    """
    if used_this_month >= MONTHLY_LIMITS[_KINDS[feature]]:
        return QuotaDecision.MONTHLY_LIMIT
    daily_limit = DAILY_LIMITS.get(feature)
    if daily_limit is not None and used_today >= daily_limit:
        return QuotaDecision.DAILY_LIMIT
    return QuotaDecision.ALLOWED


def features_sharing_monthly_limit(feature: AiFeature) -> list[AiFeature]:
    """feature と同じ月の上限を分け合う機能（feature 自身を含む）を返す。"""
    kind = _KINDS[feature]
    return [other for other, other_kind in _KINDS.items() if other_kind is kind]


def month_bounds(day: date) -> tuple[date, date]:
    """day を含む暦の月の、1日と、次の月の1日を返す（[start, end) で使う）。"""
    start = day.replace(day=1)
    if start.month == 12:
        return start, date(start.year + 1, 1, 1)
    return start, date(start.year, start.month + 1, 1)


class AiUsageStore(Protocol):
    """ai_usage を読み書きする。"""

    async def count_today(self, user_id: UUID, feature: str, day: date) -> int:
        """その人がその日にその機能を使った回数を返す。"""
        ...

    async def count_month(self, features: Sequence[str], start: date, end: date) -> int:
        """features について、全ユーザーの [start, end) の回数の合計を返す。"""
        ...

    async def increment(self, user_id: UUID, feature: str, day: date) -> None:
        """その人・その機能・その日の回数を1増やす。"""
        ...


class AiQuota:
    """回数上限を確かめ、使えるときだけ1回分を記録する。"""

    def __init__(self, store: AiUsageStore) -> None:
        self._store = store

    async def consume(self, user_id: UUID, feature: AiFeature, today: date) -> QuotaDecision:
        """もう1回使えるかを判定し、ALLOWED なら1回分を記録して返す。

        記録はリクエストのトランザクションが commit されたときに確定する。AI の失敗を
        例外にすると rollback で記録も消えるので、アダプタは失敗を戻り値で返す（backend.md）。
        1日の上限は、保存先が同じ人・同じ機能・同じ日の判定を1本ずつにして守る。
        月の上限は全ユーザーの合計なので、同時に AI を呼んでいる本数ぶん超えることがある。
        上限を無償枠の9割にしている余裕で吸収する。
        """
        start, end = month_bounds(today)
        used_this_month = await self._store.count_month(
            [other.value for other in features_sharing_monthly_limit(feature)], start, end
        )
        used_today = await self._store.count_today(user_id, feature.value, today)
        decision = decide(feature, used_today=used_today, used_this_month=used_this_month)
        if decision is QuotaDecision.ALLOWED:
            await self._store.increment(user_id, feature.value, today)
        return decision
