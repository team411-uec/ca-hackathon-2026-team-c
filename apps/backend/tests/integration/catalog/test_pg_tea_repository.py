"""catalog: TeaRepository の pgvector 実装（issue #72、JAN照合）。"""

import uuid
from collections.abc import AsyncIterator

import pytest
from psycopg import AsyncConnection

from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository

pytestmark = pytest.mark.integration


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


# JAN が一致する共有の茶葉があれば、Tea を返す
async def test_find_by_jan_returns_shared_tea_on_match(connection: AsyncConnection) -> None:
    tea_id = uuid.uuid4()
    await connection.execute(
        "insert into teas (id, name, maker, jan_code, form)"
        " values (%s, '伊藤園 おーいお茶', '伊藤園', '4901234567894', 'leaf')",
        (tea_id,),
    )
    repository = PgTeaRepository(connection)

    result = await repository.find_by_jan("4901234567894")

    assert result is not None
    assert result.id == tea_id
    assert result.name == "伊藤園 おーいお茶"
    assert result.maker == "伊藤園"


# JAN が一致する茶葉が無ければ、None を返す
async def test_find_by_jan_returns_none_when_no_match(connection: AsyncConnection) -> None:
    repository = PgTeaRepository(connection)

    result = await repository.find_by_jan("4901234567894")

    assert result is None


# JAN が一致しても、専用茶葉（owner_user_id 設定済み）は対象にしない
async def test_find_by_jan_ignores_owned_tea(connection: AsyncConnection) -> None:
    user_id = uuid.uuid4()
    tea_id = uuid.uuid4()
    await connection.execute("insert into auth.users (id) values (%s)", (user_id,))
    await connection.execute("insert into users (id) values (%s)", (user_id,))
    await connection.execute(
        "insert into teas (id, owner_user_id, name, jan_code, form)"
        " values (%s, %s, '専用の茶葉', '4901234567894', 'leaf')",
        (tea_id, user_id),
    )
    repository = PgTeaRepository(connection)

    result = await repository.find_by_jan("4901234567894")

    assert result is None
