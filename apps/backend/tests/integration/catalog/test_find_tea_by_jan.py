"""JAN の完全一致と茶葉の公開範囲を実際の DB で確認する。"""

from collections.abc import AsyncIterator
from uuid import uuid4

import pytest
from psycopg import AsyncConnection

from server.shared.db import Connection

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def lookup_by_jan():
    from server.modules.catalog.adapters.outbound.find_tea_by_jan import find_tea_by_jan

    return find_tea_by_jan


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[Connection]:
    async with await AsyncConnection.connect(database_url) as conn:
        try:
            yield conn
        finally:
            await conn.rollback()


@pytest.mark.parametrize(
    ("owner", "visible"),
    [("shared", True), ("self", True), ("other", False)],
    ids=["shared", "own", "another-users-private"],
)
async def test_returns_only_visible_exact_matches(
    connection: Connection, lookup_by_jan, owner: str, visible: bool
):
    # 共有または本人所有の茶葉だけが、同じ JAN で検索したときに見つかる。
    user_id, other_user_id, tea_id = uuid4(), uuid4(), uuid4()
    jan_code = str(tea_id.int % 10**13).zfill(13)
    await connection.execute(
        "insert into auth.users (id) values (%s), (%s)", (user_id, other_user_id)
    )
    await connection.execute("insert into users (id) values (%s), (%s)", (user_id, other_user_id))
    owner_id = {"shared": None, "self": user_id, "other": other_user_id}[owner]
    await connection.execute(
        "insert into teas (id, name, form, jan_code, owner_user_id)"
        " values (%s, '茶葉', 'leaf', %s, %s)",
        (tea_id, jan_code, owner_id),
    )

    result = await lookup_by_jan(connection, jan_code=jan_code, user_id=str(user_id))

    assert result == (str(tea_id) if visible else None)


async def test_returns_none_for_a_prefix_of_a_registered_jan(connection: Connection, lookup_by_jan):
    # 8 桁の JAN が登録済みの 13 桁 JAN の先頭と同じでも別のコードとして扱う。
    tea_id = uuid4()
    jan_code = str(tea_id.int % 10**13).zfill(13)
    await connection.execute(
        "insert into teas (id, name, form, jan_code) values (%s, '茶葉', 'leaf', %s)",
        (tea_id, jan_code),
    )

    result = await lookup_by_jan(connection, jan_code=jan_code[:8], user_id=str(uuid4()))

    assert result is None


async def test_registration_jan_search_uses_the_request_user(connection: Connection):
    # 登録用の検索関数は、同じ JAN でも利用者によって非公開の茶葉を出し分ける。
    from server.main import build_registration_jan_search

    owner_id, other_user_id, tea_id = uuid4(), uuid4(), uuid4()
    jan_code = str(tea_id.int % 10**13).zfill(13)
    await connection.execute(
        "insert into auth.users (id) values (%s), (%s)", (owner_id, other_user_id)
    )
    await connection.execute("insert into users (id) values (%s), (%s)", (owner_id, other_user_id))
    await connection.execute(
        "insert into teas (id, name, form, jan_code, owner_user_id)"
        " values (%s, '茶葉', 'leaf', %s, %s)",
        (tea_id, jan_code, owner_id),
    )

    owner_search = build_registration_jan_search(connection, user_id=str(owner_id))
    other_search = build_registration_jan_search(connection, user_id=str(other_user_id))

    assert await owner_search(jan_code) == str(tea_id)
    assert await other_search(jan_code) is None
