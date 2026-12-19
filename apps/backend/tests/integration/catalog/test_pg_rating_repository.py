"""PostgreSQL の星評価 repository（PgRatingRepository）の統合テスト（issue #40）。"""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection

from server.shared.db import Connection

pytestmark = pytest.mark.integration


async def _insert_user(connection: Connection, user_id: UUID) -> None:
    await connection.execute(
        """
        INSERT INTO auth.users (id, aud, role, is_anonymous)
        VALUES (%s, 'authenticated', 'authenticated', TRUE)
        """,
        (user_id,),
    )
    await connection.execute("INSERT INTO public.users (id) VALUES (%s)", (user_id,))


async def _insert_tea(connection: Connection) -> UUID:
    cursor = await connection.execute(
        "INSERT INTO public.teas (name, form) VALUES ('t', 'leaf') RETURNING id"
    )
    row = await cursor.fetchone()
    assert row is not None
    tea_id = row[0]
    assert isinstance(tea_id, UUID)
    return tea_id


def _run_in_rolled_back_transaction(
    database_url: str, scenario: Callable[[Connection], Awaitable[None]]
) -> None:
    async def run() -> None:
        async with await AsyncConnection.connect(database_url) as connection:
            try:
                await scenario(connection)
            finally:
                await connection.rollback()

    asyncio.run(run())


def test_upsert_creates_a_new_row(database_url: str) -> None:
    # 初めての評価は新しい行として保存され、入力した値がそのまま返る。
    from server.modules.catalog.adapters.outbound.pg_rating_repository import PgRatingRepository

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgRatingRepository(connection)

        rating = await repository.upsert(user_id, tea_id, stars=3, memo="おいしい")

        assert (rating.user_id, rating.tea_id, rating.stars, rating.memo) == (
            user_id,
            tea_id,
            3,
            "おいしい",
        )
        row = await (
            await connection.execute(
                "SELECT stars, memo FROM ratings WHERE user_id = %s AND tea_id = %s",
                (user_id, tea_id),
            )
        ).fetchone()
        assert row == (3, "おいしい")

    _run_in_rolled_back_transaction(database_url, scenario)


def test_upsert_overwrites_the_existing_row_instead_of_adding_a_second_one(
    database_url: str,
) -> None:
    # 同じユーザー・茶葉に付け直すと、行は増えず値だけ上書きされる（完了条件：1件）。
    from server.modules.catalog.adapters.outbound.pg_rating_repository import PgRatingRepository

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgRatingRepository(connection)

        await repository.upsert(user_id, tea_id, stars=1, memo="いまいち")
        rating = await repository.upsert(user_id, tea_id, stars=3, memo="やっぱりおいしい")

        assert (rating.stars, rating.memo) == (3, "やっぱりおいしい")
        rows = await (
            await connection.execute(
                "SELECT stars, memo FROM ratings WHERE user_id = %s AND tea_id = %s",
                (user_id, tea_id),
            )
        ).fetchall()
        assert rows == [(3, "やっぱりおいしい")]

    _run_in_rolled_back_transaction(database_url, scenario)


def test_upsert_allows_omitting_memo(database_url: str) -> None:
    # メモは省略できる（NULLのまま保存する）。
    from server.modules.catalog.adapters.outbound.pg_rating_repository import PgRatingRepository

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgRatingRepository(connection)

        rating = await repository.upsert(user_id, tea_id, stars=2, memo=None)

        assert rating.memo is None

    _run_in_rolled_back_transaction(database_url, scenario)


def test_upsert_raises_tea_owner_not_found_without_a_users_row(database_url: str) -> None:
    # GET /v1/me を呼ぶ前（public.users の行がない）ユーザーが評価すると、
    # 外部キー違反をそのまま出さず、ドメインの例外 TeaOwnerNotFound にする。
    from server.modules.catalog.adapters.outbound.pg_rating_repository import PgRatingRepository
    from server.modules.catalog.domain.tea import TeaOwnerNotFound

    stranger = uuid4()

    async def scenario(connection: Connection) -> None:
        tea_id = await _insert_tea(connection)
        repository = PgRatingRepository(connection)

        with pytest.raises(TeaOwnerNotFound):
            await repository.upsert(stranger, tea_id, stars=2, memo=None)

    _run_in_rolled_back_transaction(database_url, scenario)
