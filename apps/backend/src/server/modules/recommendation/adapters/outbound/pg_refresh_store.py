"""提案し直した結果を recommendation_cache に保存する PostgreSQL アダプタ。"""

from collections.abc import Sequence
from datetime import date
from typing import Any
from uuid import UUID

from psycopg.errors import ForeignKeyViolation
from psycopg.types.json import Jsonb

from server.modules.recommendation.domain.rule_based import (
    RecommendationOwnerNotFound,
    Suggestion,
)
from server.shared.db import Connection


def _to_json(item: Suggestion) -> dict[str, Any]:
    return {
        "tea_id": None if item.tea_id is None else str(item.tea_id),
        "name": item.name,
        "in_stock": item.in_stock,
        "reason": item.reason,
        "drink": item.drink,
        "brew": item.brew,
    }


def _from_json(value: dict[str, Any]) -> Suggestion:
    tea_id = value["tea_id"]
    return Suggestion(
        tea_id=None if tea_id is None else UUID(tea_id),
        name=value["name"],
        in_stock=value["in_stock"],
        reason=value["reason"],
        drink=value["drink"],
        brew=value["brew"],
    )


class PgRefreshStore:
    """RefreshStore の PostgreSQL 実装。1ユーザー1行で、日付つきの結果を持つ。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def get(self, user_id: UUID, on: date) -> list[Suggestion] | None:
        """その日に提案し直した結果を返す。なければ None。"""
        cursor = await self._connection.execute(
            """
            SELECT payload FROM public.recommendation_cache
            WHERE user_id = %s AND generated_on = %s
            """,
            (user_id, on),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return [_from_json(item) for item in row[0]["items"]]

    async def save(self, user_id: UUID, on: date, items: Sequence[Suggestion]) -> None:
        """提案し直した結果を保存する。前の日の結果は上書きする。"""
        payload = Jsonb({"items": [_to_json(item) for item in items]})
        try:
            await self._connection.execute(
                """
                INSERT INTO public.recommendation_cache (user_id, generated_on, payload)
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id)
                DO UPDATE SET generated_on = excluded.generated_on, payload = excluded.payload
                """,
                (user_id, on, payload),
            )
        except ForeignKeyViolation as error:
            raise RecommendationOwnerNotFound(str(user_id)) from error
