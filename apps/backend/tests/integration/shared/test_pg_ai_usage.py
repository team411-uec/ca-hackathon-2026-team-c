"""ai_usage を読み書きする PostgreSQL アダプタ（shared/pg_ai_usage.py）の統合テスト（#16）。

まだないアダプタは、テストの中（_store）で import する。
テストごとに新しいユーザーを作り、最後にトランザクションごと破棄する。
"""

from collections.abc import AsyncIterator
from datetime import date
from typing import Any
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection

from server.shared.db import Connection

pytestmark = pytest.mark.integration

DAY = date(2026, 12, 19)


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[Connection]:
    """テスト用の接続。書き込んだ行は最後に rollback で消す。"""
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


def _store(connection: Connection) -> Any:
    from server.shared.pg_ai_usage import PgAiUsageStore

    return PgAiUsageStore(connection)


async def _insert_user(connection: Connection) -> UUID:
    """auth.users と public.users に新しいユーザーを作る。"""
    user_id = uuid4()
    await connection.execute(
        """
        INSERT INTO auth.users (id, aud, role, is_anonymous)
        VALUES (%s, 'authenticated', 'authenticated', TRUE)
        """,
        (user_id,),
    )
    await connection.execute("INSERT INTO public.users (id) VALUES (%s)", (user_id,))
    return user_id


async def _set_count(
    connection: Connection, user_id: UUID, feature: str, day: date, count: int
) -> None:
    await connection.execute(
        "INSERT INTO public.ai_usage (user_id, used_on, feature, count) VALUES (%s, %s, %s, %s)",
        (user_id, day, feature, count),
    )


# 記録がなければ0回。increment するたびに、その人・その機能・その日の回数が1ずつ増える。
async def test_increment_and_count_today(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    store = _store(connection)

    assert await store.count_today(user_id, "photo_read", DAY) == 0
    await store.increment(user_id, "photo_read", DAY)
    await store.increment(user_id, "photo_read", DAY)

    assert await store.count_today(user_id, "photo_read", DAY) == 2
    assert await store.count_today(user_id, "photo_read", date(2026, 12, 20)) == 0
    assert await store.count_today(user_id, "recommend_today", DAY) == 0
    cursor = await connection.execute(
        "SELECT count(*) FROM public.ai_usage WHERE user_id = %s", (user_id,)
    )
    assert await cursor.fetchone() == (1,)


# 月の回数は、指定した機能について、全ユーザーの [start, end) の日の回数を合計する。
async def test_count_month_sums_features_and_users_in_range(connection: Connection) -> None:
    user_a = await _insert_user(connection)
    user_b = await _insert_user(connection)
    await _set_count(connection, user_a, "photo_read", date(2026, 12, 1), 3)
    await _set_count(connection, user_b, "tea_completion", date(2026, 12, 31), 4)
    await _set_count(connection, user_b, "text_embedding", date(2026, 12, 10), 100)
    await _set_count(connection, user_a, "photo_read", date(2026, 11, 30), 50)
    await _set_count(connection, user_a, "photo_read", date(2027, 1, 1), 70)
    store = _store(connection)

    total = await store.count_month(
        ["photo_read", "tea_completion"], date(2026, 12, 1), date(2027, 1, 1)
    )

    # ほかのテストや既存の行の分を除くため、このテストで作ったユーザーの分だけを確かめる
    cursor = await connection.execute(
        """
        SELECT coalesce(sum(count), 0) FROM public.ai_usage
        WHERE user_id NOT IN (%s, %s)
          AND feature = ANY(%s) AND used_on >= %s AND used_on < %s
        """,
        (user_a, user_b, ["photo_read", "tea_completion"], date(2026, 12, 1), date(2027, 1, 1)),
    )
    row = await cursor.fetchone()
    assert row is not None
    assert total - row[0] == 7
