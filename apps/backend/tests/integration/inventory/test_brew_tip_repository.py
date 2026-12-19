"""tips を1件選ぶ repository（PgTipRepository）の統合テスト。

シードの tips は全 worktree で共有しているので、1つのトランザクションの中で tips を入れ替え、
最後に必ずロールバックする（他の接続からは入れ替えが見えない）。
"""

from collections.abc import AsyncIterator

import pytest
from psycopg import AsyncConnection
from psycopg.rows import TupleRow

pytestmark = pytest.mark.integration


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection[TupleRow]]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        # シードの tips をこのトランザクションの中でだけ消し、テストの tips だけにする
        await conn.execute("DELETE FROM tips")
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


async def _insert_tip(connection: AsyncConnection[TupleRow], body: str, *, approved: bool) -> None:
    await connection.execute(
        "INSERT INTO tips (body, author_type, approved) VALUES (%s, 'llm', %s)",
        (body, approved),
    )


async def test_pick_random_approved_returns_none_when_no_tip_is_approved(
    connection: AsyncConnection[TupleRow],
):
    # 承認されていない tips しかなければ、何も返さない（None）。
    from server.modules.inventory.adapters.outbound.pg_tip_repository import PgTipRepository

    await _insert_tip(connection, "未承認の tips", approved=False)

    assert await PgTipRepository(connection).pick_random_approved() is None


async def test_pick_random_approved_never_returns_unapproved_tip(
    connection: AsyncConnection[TupleRow],
):
    # 承認済みと未承認が混ざっていても、承認済みのものだけを返す（何度選んでも同じ）。
    from server.modules.inventory.adapters.outbound.pg_tip_repository import PgTipRepository

    await _insert_tip(connection, "承認済みの tips", approved=True)
    await _insert_tip(connection, "未承認の tips", approved=False)
    repository = PgTipRepository(connection)

    for _ in range(20):
        tip = await repository.pick_random_approved()
        assert tip is not None
        assert tip.body == "承認済みの tips"


async def test_pick_random_approved_returns_different_tips_over_calls(
    connection: AsyncConnection[TupleRow],
):
    # 決まった1件ではなく、承認済みの中から毎回選び直す（50回選べば2件とも出る。
    # 偶然どちらか一方だけになる確率は 2 × (1/2)^50 で無視できる）。
    from server.modules.inventory.adapters.outbound.pg_tip_repository import PgTipRepository

    await _insert_tip(connection, "tips A", approved=True)
    await _insert_tip(connection, "tips B", approved=True)
    repository = PgTipRepository(connection)

    bodies = set()
    for _ in range(50):
        tip = await repository.pick_random_approved()
        assert tip is not None
        bodies.add(tip.body)

    assert bodies == {"tips A", "tips B"}
