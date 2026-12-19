"""catalog: 新規茶葉の空欄補完（issue #27）。

実際のDBに対して、既存の値が上書きされないこと・tea_field_sourcesへの記録を確認する。
"""

import uuid
from collections.abc import AsyncIterator

import pytest
from psycopg import AsyncConnection

from server.modules.catalog.application.complete_new_tea_fields import (
    complete_new_tea_fields,
)

pytestmark = pytest.mark.integration


class _FakeCompleter:
    def __init__(self, response: dict[str, object]) -> None:
        self._response = response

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


async def _insert_tea(
    connection: AsyncConnection, *, origin_country: str | None, liquor_color: str | None
) -> uuid.UUID:
    tea_id = uuid.uuid4()
    await connection.execute(
        "insert into teas (id, name, form, origin_country, liquor_color)"
        " values (%s, 't', 'leaf', %s, %s)",
        (tea_id, origin_country, liquor_color),
    )
    return tea_id


# 空欄だった項目が、completer が返した値で埋まる
async def test_fills_blank_fields_with_completer_response(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection, origin_country=None, liquor_color=None)
    completer = _FakeCompleter({"origin_country": "スリランカ", "liquor_color": "オレンジ"})

    await complete_new_tea_fields(tea_id, connection, completer)

    row = await (
        await connection.execute(
            "select origin_country, liquor_color from teas where id = %s", (tea_id,)
        )
    ).fetchone()
    assert row == ("スリランカ", "オレンジ")


# 既存の値（null でない）は、completer が何を返しても上書きされない
async def test_does_not_overwrite_existing_values(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection, origin_country="インド", liquor_color=None)
    completer = _FakeCompleter({"origin_country": "スリランカ", "liquor_color": "オレンジ"})

    await complete_new_tea_fields(tea_id, connection, completer)

    row = await (
        await connection.execute(
            "select origin_country, liquor_color from teas where id = %s", (tea_id,)
        )
    ).fetchone()
    assert row == ("インド", "オレンジ")


# 埋めた項目について、tea_field_sources に source='ai' で記録される
async def test_records_ai_as_the_source_of_filled_fields(connection: AsyncConnection) -> None:
    tea_id = await _insert_tea(connection, origin_country=None, liquor_color=None)
    completer = _FakeCompleter({"origin_country": "スリランカ"})

    await complete_new_tea_fields(tea_id, connection, completer)

    rows = await (
        await connection.execute(
            "select field_name, source from tea_field_sources where tea_id = %s", (tea_id,)
        )
    ).fetchall()
    assert rows == [("origin_country", "ai")]


# completer が何も返さなければ、teas は変更されない
async def test_leaves_teas_unchanged_when_completer_returns_nothing(
    connection: AsyncConnection,
) -> None:
    tea_id = await _insert_tea(connection, origin_country=None, liquor_color=None)
    completer = _FakeCompleter({})

    await complete_new_tea_fields(tea_id, connection, completer)

    row = await (
        await connection.execute(
            "select origin_country, liquor_color from teas where id = %s", (tea_id,)
        )
    ).fetchone()
    assert row == (None, None)
