"""PostgreSQL の自分用メモ repository（PgTeaNoteRepository）の統合テスト（issue #44）。"""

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


def test_set_creates_a_new_note(database_url: str) -> None:
    # 初めてのメモは新しい行として保存される。
    from server.modules.catalog.adapters.outbound.pg_tea_note_repository import (
        PgTeaNoteRepository,
    )

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgTeaNoteRepository(connection)

        await repository.set(user_id, tea_id, "rarity", "2")

        row = await (
            await connection.execute(
                "SELECT value FROM user_tea_notes WHERE user_id = %s AND tea_id = %s"
                " AND field_name = 'rarity'",
                (user_id, tea_id),
            )
        ).fetchone()
        assert row == ("2",)

    _run_in_rolled_back_transaction(database_url, scenario)


def test_set_overwrites_the_existing_note_instead_of_adding_a_second_one(
    database_url: str,
) -> None:
    # 同じ項目に付け直すと、行は増えず値だけ上書きされる。
    from server.modules.catalog.adapters.outbound.pg_tea_note_repository import (
        PgTeaNoteRepository,
    )

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgTeaNoteRepository(connection)

        await repository.set(user_id, tea_id, "rarity", "1")
        await repository.set(user_id, tea_id, "rarity", "3")

        rows = await (
            await connection.execute(
                "SELECT value FROM user_tea_notes WHERE user_id = %s AND tea_id = %s"
                " AND field_name = 'rarity'",
                (user_id, tea_id),
            )
        ).fetchall()
        assert rows == [("3",)]

    _run_in_rolled_back_transaction(database_url, scenario)


def test_delete_removes_the_note(database_url: str) -> None:
    # メモを消すと行がなくなる。
    from server.modules.catalog.adapters.outbound.pg_tea_note_repository import (
        PgTeaNoteRepository,
    )

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgTeaNoteRepository(connection)
        await repository.set(user_id, tea_id, "rarity", "2")

        await repository.delete(user_id, tea_id, "rarity")

        row = await (
            await connection.execute(
                "SELECT value FROM user_tea_notes WHERE user_id = %s AND tea_id = %s"
                " AND field_name = 'rarity'",
                (user_id, tea_id),
            )
        ).fetchone()
        assert row is None

    _run_in_rolled_back_transaction(database_url, scenario)


def test_delete_of_a_note_that_does_not_exist_is_a_no_op(database_url: str) -> None:
    # 存在しないメモを消そうとしてもエラーにしない。
    from server.modules.catalog.adapters.outbound.pg_tea_note_repository import (
        PgTeaNoteRepository,
    )

    user_id = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_id)
        tea_id = await _insert_tea(connection)
        repository = PgTeaNoteRepository(connection)

        await repository.delete(user_id, tea_id, "rarity")

    _run_in_rolled_back_transaction(database_url, scenario)


def test_notes_are_isolated_per_user(database_url: str) -> None:
    # 他のユーザーが同じ茶葉に付けたメモは、影響し合わない（完了条件：本人にだけ反映される）。
    from server.modules.catalog.adapters.outbound.pg_tea_note_repository import (
        PgTeaNoteRepository,
    )

    user_a = uuid4()
    user_b = uuid4()

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user_a)
        await _insert_user(connection, user_b)
        tea_id = await _insert_tea(connection)
        repository = PgTeaNoteRepository(connection)

        await repository.set(user_a, tea_id, "rarity", "1")
        await repository.set(user_b, tea_id, "rarity", "3")
        await repository.delete(user_a, tea_id, "rarity")

        row = await (
            await connection.execute(
                "SELECT value FROM user_tea_notes WHERE user_id = %s AND tea_id = %s"
                " AND field_name = 'rarity'",
                (user_b, tea_id),
            )
        ).fetchone()
        assert row == ("3",)

    _run_in_rolled_back_transaction(database_url, scenario)
