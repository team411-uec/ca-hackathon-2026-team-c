"""ai_usage を読み書きする PostgreSQL アダプタ（ai_quota.AiUsageStore の実装）。"""

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from server.shared.db import Connection


class PgAiUsageStore:
    """AiUsageStore の PostgreSQL 実装。1行は (user_id, used_on, feature) ごとの回数。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def count_today(self, user_id: UUID, feature: str, day: date) -> int:
        """その人がその日にその機能を使った回数を返す。記録がなければ 0。

        同じ人・同じ機能・同じ日の判定が同時に走らないよう、トランザクションが終わるまで
        ロックを取ってから読む。記録はリクエストのトランザクションの commit で確定するので、
        ロックがないと、AI の応答を待つ間に来た別のリクエストが増える前の回数を読み、
        1日の上限を同時に送った本数ぶん超えてしまう。
        """
        await self._connection.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"ai_usage:{user_id}:{feature}:{day.isoformat()}",),
        )
        cursor = await self._connection.execute(
            """
            SELECT count FROM public.ai_usage
            WHERE user_id = %s AND used_on = %s AND feature = %s
            """,
            (user_id, day, feature),
        )
        row = await cursor.fetchone()
        return 0 if row is None else int(row[0])

    async def count_month(self, features: Sequence[str], start: date, end: date) -> int:
        """features について、全ユーザーの [start, end) の回数の合計を返す。"""
        cursor = await self._connection.execute(
            """
            SELECT coalesce(sum(count), 0) FROM public.ai_usage
            WHERE feature = ANY(%s) AND used_on >= %s AND used_on < %s
            """,
            (list(features), start, end),
        )
        row = await cursor.fetchone()
        return 0 if row is None else int(row[0])

    async def increment(self, user_id: UUID, feature: str, day: date) -> None:
        """その人・その機能・その日の回数を1増やす（行がなければ1で作る）。"""
        await self._connection.execute(
            """
            INSERT INTO public.ai_usage (user_id, used_on, feature, count)
            VALUES (%s, %s, %s, 1)
            ON CONFLICT (user_id, used_on, feature)
            DO UPDATE SET count = public.ai_usage.count + 1
            """,
            (user_id, day, feature),
        )
