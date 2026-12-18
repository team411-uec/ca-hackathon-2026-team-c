"""catalog: 写真登録の確定向け茶葉作成・修正履歴（issue #73）。"""

import uuid
from collections.abc import AsyncIterator

import pytest
from psycopg import AsyncConnection
from server.modules.catalog.application.create_tea_from_registration import (
    create_tea_from_registration,
)

pytestmark = pytest.mark.integration


class _FakeCompleter:
    def __init__(self, response: dict[str, object] | None = None) -> None:
        self._response = response or {}

    async def complete(
        self, known_fields: dict[str, object], blank_field_names: list[str]
    ) -> dict[str, object]:
        return self._response


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[AsyncConnection]:
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


async def _insert_user(connection: AsyncConnection) -> uuid.UUID:
    user_id = uuid.uuid4()
    await connection.execute("insert into auth.users (id) values (%s)", (user_id,))
    await connection.execute("insert into users (id) values (%s)", (user_id,))
    return user_id


# teas に新しい行が作られ、confirmed_fields の値が入る
async def test_creates_a_tea_with_the_confirmed_fields(connection: AsyncConnection) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter()

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf", "maker": "伊藤園"},
        completer=completer,
    )

    row = await (
        await connection.execute("select name, form, maker from teas where id = %s", (tea_id,))
    ).fetchone()
    assert row == ("おーいお茶", "leaf", "伊藤園")


# draft と異なる確定値は、tea_edits に履歴として記録される
async def test_records_tea_edits_for_fields_that_differ_from_the_draft(
    connection: AsyncConnection,
) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter()

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf", "maker": "不明メーカー"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf", "maker": "伊藤園"},
        completer=completer,
    )

    rows = await (
        await connection.execute(
            "select field_name, old_value, new_value, user_id from tea_edits where tea_id = %s",
            (tea_id,),
        )
    ).fetchall()
    assert rows == [("maker", "不明メーカー", "伊藤園", user_id)]


# draft と同じ値の項目は、tea_edits に記録されない
async def test_does_not_record_tea_edits_for_unchanged_fields(
    connection: AsyncConnection,
) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter()

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf"},
        completer=completer,
    )

    rows = await (
        await connection.execute("select field_name from tea_edits where tea_id = %s", (tea_id,))
    ).fetchall()
    assert rows == []


# draft に無かった項目（ユーザーが新たに入力した項目）も、old_value=None として記録される
async def test_records_tea_edits_with_null_old_value_for_fields_missing_from_the_draft(
    connection: AsyncConnection,
) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter()

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf", "maker": "伊藤園"},
        completer=completer,
    )

    rows = await (
        await connection.execute(
            "select field_name, old_value, new_value from tea_edits where tea_id = %s", (tea_id,)
        )
    ).fetchall()
    assert rows == [("maker", None, "伊藤園")]


# completer が返した値で、確定情報に無かった空欄が補完される（#27との連携）
async def test_fills_remaining_blanks_using_the_completer(connection: AsyncConnection) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter({"origin_country": "スリランカ"})

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf"},
        completer=completer,
    )

    row = await (
        await connection.execute("select origin_country from teas where id = %s", (tea_id,))
    ).fetchone()
    assert row == ("スリランカ",)


# 呼び出し元がロールバックすると、teas・tea_edits への書き込みはどちらも残らない
async def test_rolls_back_together_with_the_callers_transaction(
    connection: AsyncConnection,
) -> None:
    user_id = await _insert_user(connection)
    completer = _FakeCompleter()

    tea_id = await create_tea_from_registration(
        connection,
        user_id=user_id,
        draft_fields={"name": "おーいお茶", "form": "leaf", "maker": "不明メーカー"},
        confirmed_fields={"name": "おーいお茶", "form": "leaf", "maker": "伊藤園"},
        completer=completer,
    )
    await connection.rollback()

    async with await AsyncConnection.connect(connection.info.dsn) as other_connection:
        tea_row = await (
            await other_connection.execute("select id from teas where id = %s", (tea_id,))
        ).fetchone()
        edit_rows = await (
            await other_connection.execute("select id from tea_edits where tea_id = %s", (tea_id,))
        ).fetchall()
    assert tea_row is None
    assert edit_rows == []
