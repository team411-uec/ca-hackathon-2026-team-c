"""おすすめ（仮の版）で使う PostgreSQL アダプタの統合テスト。

在庫を読む PgStockReader と、提案し直した結果を保存する PgRefreshStore を確かめる。
まだないアダプタと domain の型は、テストの中で import する。
テストごとに新しいユーザー・茶葉を作り、最後にトランザクションごと破棄する。
"""

from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection

from server.shared.db import Connection

pytestmark = pytest.mark.integration


@pytest.fixture
async def connection(database_url: str) -> AsyncIterator[Connection]:
    """テスト用の接続。書き込んだ行は最後に rollback で消す。"""
    conn = await AsyncConnection.connect(database_url, autocommit=False)
    try:
        yield conn
    finally:
        await conn.rollback()
        await conn.close()


def _stock_reader(connection: Connection) -> Any:
    from server.modules.recommendation.adapters.outbound.pg_stock_reader import PgStockReader

    return PgStockReader(connection)


def _refresh_store(connection: Connection) -> Any:
    from server.modules.recommendation.adapters.outbound.pg_refresh_store import (
        PgRefreshStore,
    )

    return PgRefreshStore(connection)


def _suggestion(name: str, tea_id: UUID | None = None) -> Any:
    from server.modules.recommendation.domain.rule_based import Suggestion

    return Suggestion(
        tea_id=tea_id,
        name=name,
        in_stock=tea_id is not None,
        reason="理由",
        drink="ホット・ストレート",
        brew="熱湯で3分",
    )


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


async def _insert_tea(
    connection: Connection,
    *,
    name: str,
    form: str,
    leaf_g_per_cup: str | None = None,
    brew_temp_c: int | None = None,
    brew_time_sec: int | None = None,
) -> UUID:
    cursor = await connection.execute(
        """
        INSERT INTO public.teas (name, form, leaf_g_per_cup, brew_temp_c, brew_time_sec)
        VALUES (%s, %s, %s, %s, %s) RETURNING id
        """,
        (
            name,
            form,
            None if leaf_g_per_cup is None else Decimal(leaf_g_per_cup),
            brew_temp_c,
            brew_time_sec,
        ),
    )
    row = await cursor.fetchone()
    assert row is not None
    value = row[0]
    assert isinstance(value, UUID)
    return value


async def _insert_leaf_lot(
    connection: Connection,
    user_id: UUID,
    tea_id: UUID,
    *,
    remaining_g: str = "30",
    grams_per_cup: str | None = "3",
    opened_on: date | None = None,
    finished: bool = False,
) -> None:
    await connection.execute(
        """
        INSERT INTO public.inventory_lots
          (user_id, tea_id, total_g, remaining_g, grams_per_cup, opened_on, finished)
        VALUES (%s, %s, 100, %s, %s, %s, %s)
        """,
        (
            user_id,
            tea_id,
            Decimal(remaining_g),
            None if grams_per_cup is None else Decimal(grams_per_cup),
            opened_on,
            finished,
        ),
    )


async def _insert_teabag_lot(
    connection: Connection, user_id: UUID, tea_id: UUID, *, remaining_count: int
) -> None:
    await connection.execute(
        """
        INSERT INTO public.inventory_lots (user_id, tea_id, total_count, remaining_count)
        VALUES (%s, %s, 20, %s)
        """,
        (user_id, tea_id, remaining_count),
    )


# ---- PgStockReader ----


# 自分の飲み切っていない在庫を、茶葉名・開封日・残り杯数・淹れ方つきで返す。
async def test_list_stock_returns_own_active_lots(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    other_id = await _insert_user(connection)
    leaf = await _insert_tea(
        connection, name="ダージリン", form="leaf", brew_temp_c=95, brew_time_sec=180
    )
    bag = await _insert_tea(connection, name="アールグレイ", form="teabag")
    await _insert_leaf_lot(connection, user_id, leaf, opened_on=date(2026, 12, 1))
    await _insert_teabag_lot(connection, user_id, bag, remaining_count=7)
    await _insert_leaf_lot(connection, user_id, leaf, finished=True)
    await _insert_teabag_lot(connection, other_id, bag, remaining_count=3)

    lots = await _stock_reader(connection).list_stock(user_id)

    by_name = sorted(lots, key=lambda lot: lot.tea_name)
    assert [(lot.tea_name, lot.remaining_cups) for lot in by_name] == [
        ("アールグレイ", 7),
        ("ダージリン", 10),
    ]
    darjeeling = by_name[1]
    assert darjeeling.tea_id == leaf
    assert darjeeling.opened_on == date(2026, 12, 1)
    assert (darjeeling.brew_temp_c, darjeeling.brew_time_sec) == (95, 180)


# リーフの1杯分が在庫にないときは、茶葉の推奨量で残り杯数を出す。どちらもなければ None。
async def test_list_stock_leaf_cups_fallback(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    with_tea_amount = await _insert_tea(
        connection, name="茶葉に推奨量あり", form="leaf", leaf_g_per_cup="2.5"
    )
    without_amount = await _insert_tea(connection, name="推奨量なし", form="leaf")
    await _insert_leaf_lot(connection, user_id, with_tea_amount, grams_per_cup=None)
    await _insert_leaf_lot(connection, user_id, without_amount, grams_per_cup=None)

    lots = await _stock_reader(connection).list_stock(user_id)

    cups = {lot.tea_name: lot.remaining_cups for lot in lots}
    assert cups == {"茶葉に推奨量あり": 12, "推奨量なし": None}


# ---- PgRefreshStore ----


# 保存した結果を、同じ日付で読み返せる。違う日付なら None。
async def test_refresh_store_round_trip(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = uuid4()
    items = [_suggestion("ダージリン", tea_id), _suggestion("ウバ")]
    store = _refresh_store(connection)

    await store.save(user_id, date(2026, 12, 19), items)

    assert await store.get(user_id, date(2026, 12, 19)) == items
    assert await store.get(user_id, date(2026, 12, 20)) is None


# 次の日に保存し直すと、前の日の結果を上書きする（1ユーザー1行）。
async def test_refresh_store_overwrites(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    store = _refresh_store(connection)
    await store.save(user_id, date(2026, 12, 19), [_suggestion("ウバ")])

    await store.save(user_id, date(2026, 12, 20), [_suggestion("アッサム")])

    assert await store.get(user_id, date(2026, 12, 19)) is None
    assert await store.get(user_id, date(2026, 12, 20)) == [_suggestion("アッサム")]
    cursor = await connection.execute(
        "SELECT count(*) FROM public.recommendation_cache WHERE user_id = %s", (user_id,)
    )
    assert await cursor.fetchone() == (1,)


# public.users の行がないユーザーの保存は RecommendationOwnerNotFound にする。
async def test_refresh_store_without_user_row(connection: Connection) -> None:
    from server.modules.recommendation.domain.rule_based import RecommendationOwnerNotFound

    with pytest.raises(RecommendationOwnerNotFound):
        await _refresh_store(connection).save(uuid4(), date(2026, 12, 19), [_suggestion("ウバ")])
