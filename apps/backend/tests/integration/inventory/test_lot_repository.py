"""在庫（inventory_lots）を読み書きする PostgreSQL アダプタの統合テスト（#85・#36）。

まだないアダプタと domain の型は、テストの中（_repository など）で import する。
未実装の間も収集エラーで全体が止まらず、このファイルのテストだけが失敗するようにするため。
テストごとに新しいユーザー・茶葉を作り、最後にトランザクションごと破棄する。
"""

from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection, AsyncCursor
from psycopg.rows import TupleRow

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


def _repository(connection: Connection) -> Any:
    """テスト対象のアダプタを作る。"""
    from server.modules.inventory.adapters.outbound.pg_lot_repository import PgLotRepository

    return PgLotRepository(connection)


async def _returned_id(cursor: AsyncCursor[TupleRow]) -> UUID:
    """INSERT ... RETURNING id の結果から ID を取り出す。"""
    row = await cursor.fetchone()
    assert row is not None
    value = row[0]
    assert isinstance(value, UUID)
    return value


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
    connection: Connection, *, form: str, name: str = "テスト紅茶", owner: UUID | None = None
) -> UUID:
    """茶葉を作る。owner が None なら共有の茶葉。"""
    cursor = await connection.execute(
        "INSERT INTO public.teas (name, form, owner_user_id) VALUES (%s, %s, %s) RETURNING id",
        (name, form, owner),
    )
    return await _returned_id(cursor)


async def _insert_leaf_lot(
    connection: Connection,
    user_id: UUID,
    tea_id: UUID,
    *,
    total_g: str = "100",
    remaining_g: str = "30",
    grams_per_cup: str | None = "3",
    finished: bool = False,
) -> UUID:
    """リーフの在庫を作る。"""
    cursor = await connection.execute(
        """
        INSERT INTO public.inventory_lots
          (user_id, tea_id, total_g, remaining_g, grams_per_cup, container,
           purchased_on, opened_on, finished)
        VALUES (%s, %s, %s, %s, %s, 'can', '2026-11-01', '2026-11-02', %s)
        RETURNING id
        """,
        (
            user_id,
            tea_id,
            Decimal(total_g),
            Decimal(remaining_g),
            None if grams_per_cup is None else Decimal(grams_per_cup),
            finished,
        ),
    )
    return await _returned_id(cursor)


async def _insert_teabag_lot(
    connection: Connection,
    user_id: UUID,
    tea_id: UUID,
    *,
    total_count: int = 20,
    remaining_count: int = 12,
) -> UUID:
    """ティーバッグの在庫を作る。"""
    cursor = await connection.execute(
        """
        INSERT INTO public.inventory_lots
          (user_id, tea_id, total_count, remaining_count, container)
        VALUES (%s, %s, %s, %s, 'box')
        RETURNING id
        """,
        (user_id, tea_id, total_count, remaining_count),
    )
    return await _returned_id(cursor)


async def _lot_row(connection: Connection, lot_id: UUID) -> tuple[Any, ...]:
    """在庫の行を DB から直接読む。"""
    cursor = await connection.execute(
        """
        SELECT user_id, tea_id, total_g, remaining_g, grams_per_cup,
               total_count, remaining_count, container, purchased_on, opened_on, finished
        FROM public.inventory_lots WHERE id = %s
        """,
        (lot_id,),
    )
    row = await cursor.fetchone()
    assert row is not None
    return row


async def _lot_exists(connection: Connection, lot_id: UUID) -> bool:
    """在庫の行が DB に残っているかを返す。"""
    cursor = await connection.execute(
        "SELECT 1 FROM public.inventory_lots WHERE id = %s", (lot_id,)
    )
    return await cursor.fetchone() is not None


async def _insert_brew(connection: Connection, user_id: UUID, tea_id: UUID, lot_id: UUID) -> UUID:
    """在庫から 3g 減らした、淹れた記録（brew_logs と brew_log_lots）を作る。"""
    cursor = await connection.execute(
        """
        INSERT INTO public.brew_logs (user_id, tea_id, cups, consumed_g)
        VALUES (%s, %s, 1, 3)
        RETURNING id
        """,
        (user_id, tea_id),
    )
    brew_id = await _returned_id(cursor)
    await connection.execute(
        "INSERT INTO public.brew_log_lots (brew_id, lot_id, consumed_g) VALUES (%s, %s, 3)",
        (brew_id, lot_id),
    )
    return brew_id


async def _brew_rows(connection: Connection, brew_id: UUID) -> tuple[int, int]:
    """淹れた記録について、brew_logs の行数と brew_log_lots の行数を返す。"""
    logs = await connection.execute(
        "SELECT count(*) FROM public.brew_logs WHERE id = %s", (brew_id,)
    )
    log_row = await logs.fetchone()
    lots = await connection.execute(
        "SELECT count(*) FROM public.brew_log_lots WHERE brew_id = %s", (brew_id,)
    )
    lot_row = await lots.fetchone()
    assert log_row is not None
    assert lot_row is not None
    log_count, lot_count = log_row[0], lot_row[0]
    assert isinstance(log_count, int)
    assert isinstance(lot_count, int)
    return log_count, lot_count


# ---- get（#85） ----


# リーフの在庫は、全体量・残量・1杯分の使用量(g)と茶葉の形態・名前を返し、個数は None。
async def test_get_returns_leaf_grams(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf", name="ダージリン")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)

    lot = await _repository(connection).get(user_id, lot_id)

    assert lot is not None
    assert lot.id == lot_id
    assert lot.tea_id == tea_id
    assert lot.tea_name == "ダージリン"
    assert lot.form == "leaf"
    assert lot.total_g == Decimal("100")
    assert lot.remaining_g == Decimal("30")
    assert lot.grams_per_cup == Decimal("3")
    assert lot.total_count is None
    assert lot.remaining_count is None
    assert lot.container == "can"
    assert lot.purchased_on == date(2026, 11, 1)
    assert lot.opened_on == date(2026, 11, 2)
    assert lot.finished is False
    assert lot.created_at is not None


# ティーバッグの在庫は、全体の個数と残りの個数を返し、g の項目は None。
async def test_get_returns_teabag_count(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="teabag")
    lot_id = await _insert_teabag_lot(
        connection, user_id, tea_id, total_count=20, remaining_count=12
    )

    lot = await _repository(connection).get(user_id, lot_id)

    assert lot is not None
    assert lot.form == "teabag"
    assert lot.total_count == 20
    assert lot.remaining_count == 12
    assert lot.total_g is None
    assert lot.remaining_g is None
    assert lot.grams_per_cup is None


# 存在しない在庫 ID なら None を返す。
async def test_get_returns_none_for_missing_lot(connection: Connection) -> None:
    user_id = await _insert_user(connection)

    assert await _repository(connection).get(user_id, uuid4()) is None


# 他人の在庫は、ID が正しくても None を返す（値を返さない）。
async def test_get_returns_none_for_other_users_lot(connection: Connection) -> None:
    owner = await _insert_user(connection)
    other = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, owner, tea_id)

    assert await _repository(connection).get(other, lot_id) is None
    assert await _repository(connection).get(owner, lot_id) is not None


# ---- list_active ----


# 一覧には本人の飲み切っていない在庫だけを返す（他人の在庫・finished の在庫は返さない）。
async def test_list_active_returns_only_own_unfinished_lots(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    other = await _insert_user(connection)
    leaf_tea = await _insert_tea(connection, form="leaf")
    teabag_tea = await _insert_tea(connection, form="teabag")
    leaf_lot = await _insert_leaf_lot(connection, user_id, leaf_tea)
    teabag_lot = await _insert_teabag_lot(connection, user_id, teabag_tea)
    await _insert_leaf_lot(connection, user_id, leaf_tea, finished=True)
    await _insert_leaf_lot(connection, other, leaf_tea)

    lots = await _repository(connection).list_active(user_id)

    assert {lot.id for lot in lots} == {leaf_lot, teabag_lot}


# ---- add ----


# リーフの在庫を追加すると、g の列に値が入り、個数の列は NULL になる。
async def test_add_leaf_lot(connection: Connection) -> None:
    from server.modules.inventory.domain.lot import NewLot

    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf", name="アッサム")
    new_lot = NewLot(
        tea_id=tea_id,
        total_g=Decimal("50"),
        remaining_g=Decimal("30"),
        grams_per_cup=Decimal("2.5"),
        total_count=None,
        remaining_count=None,
        container="zip_bag",
        purchased_on=date(2026, 12, 1),
        opened_on=None,
    )

    lot = await _repository(connection).add(user_id, new_lot)

    assert lot.tea_id == tea_id
    assert lot.tea_name == "アッサム"
    assert lot.form == "leaf"
    assert lot.remaining_g == Decimal("30")
    assert lot.finished is False
    assert await _lot_row(connection, lot.id) == (
        user_id,
        tea_id,
        Decimal("50"),
        Decimal("30"),
        Decimal("2.5"),
        None,
        None,
        "zip_bag",
        date(2026, 12, 1),
        None,
        False,
    )


# ティーバッグの在庫を追加すると、個数の列に値が入り、g の列は NULL になる。
async def test_add_teabag_lot(connection: Connection) -> None:
    from server.modules.inventory.domain.lot import NewLot

    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="teabag")
    new_lot = NewLot(
        tea_id=tea_id,
        total_g=None,
        remaining_g=None,
        grams_per_cup=None,
        total_count=20,
        remaining_count=20,
        container=None,
        purchased_on=None,
        opened_on=None,
    )

    lot = await _repository(connection).add(user_id, new_lot)

    assert lot.form == "teabag"
    assert lot.remaining_count == 20
    row = await _lot_row(connection, lot.id)
    assert row[2:7] == (None, None, None, 20, 20)


# ---- update ----


# 本人の在庫を更新すると、残量・1杯分の使用量・保存容器・開封日・finished が DB に入る。
async def test_update_writes_changed_values(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)
    repository = _repository(connection)
    lot = await repository.get(user_id, lot_id)
    assert lot is not None

    updated = await repository.update(
        user_id,
        replace(
            lot,
            remaining_g=Decimal("25"),
            grams_per_cup=Decimal("2.5"),
            container="clip_bag",
            opened_on=date(2026, 12, 10),
            finished=True,
        ),
    )

    assert updated is not None
    assert updated.remaining_g == Decimal("25")
    row = await _lot_row(connection, lot_id)
    assert row[3:5] == (Decimal("25"), Decimal("2.5"))
    assert row[7] == "clip_bag"
    assert row[9] == date(2026, 12, 10)
    assert row[10] is True


# 保存容器・開封日を None にして更新すると、DB の値も NULL になる。
async def test_update_writes_null_container_and_opened_on(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)
    repository = _repository(connection)
    lot = await repository.get(user_id, lot_id)
    assert lot is not None
    await repository.update(
        user_id, replace(lot, container="clip_bag", opened_on=date(2026, 12, 10))
    )

    updated = await repository.update(user_id, replace(lot, container=None, opened_on=None))

    assert updated is not None
    assert updated.container is None
    assert updated.opened_on is None
    row = await _lot_row(connection, lot_id)
    assert row[7] is None
    assert row[9] is None


# ティーバッグの全体の個数と残りの個数を更新できる。
async def test_update_writes_teabag_counts(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="teabag")
    lot_id = await _insert_teabag_lot(connection, user_id, tea_id, total_count=20)
    repository = _repository(connection)
    lot = await repository.get(user_id, lot_id)
    assert lot is not None

    await repository.update(user_id, replace(lot, total_count=25, remaining_count=25))

    row = await _lot_row(connection, lot_id)
    assert row[5:7] == (25, 25)


# 他人の在庫は更新せず None を返す。
async def test_update_ignores_other_users_lot(connection: Connection) -> None:
    owner = await _insert_user(connection)
    other = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, owner, tea_id, remaining_g="30")
    repository = _repository(connection)
    lot = await repository.get(owner, lot_id)
    assert lot is not None

    result = await repository.update(other, replace(lot, remaining_g=Decimal("0"), finished=True))

    assert result is None
    row = await _lot_row(connection, lot_id)
    assert row[3] == Decimal("30")
    assert row[10] is False


# 飲み切り（finished=True に更新）では行を消さず、その在庫を使った淹れた記録も残る。
async def test_update_finished_keeps_lot_and_brew_records(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)
    brew_id = await _insert_brew(connection, user_id, tea_id, lot_id)
    repository = _repository(connection)
    lot = await repository.get(user_id, lot_id)
    assert lot is not None

    await repository.update(user_id, replace(lot, finished=True))

    assert (await _lot_row(connection, lot_id))[10] is True
    assert await _brew_rows(connection, brew_id) == (1, 1)
    assert await repository.list_active(user_id) == []


# ---- delete ----


# 本人の在庫を消すと True を返し、行が DB から消える。
async def test_delete_removes_own_lot(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)
    kept_id = await _insert_leaf_lot(connection, user_id, tea_id)

    assert await _repository(connection).delete(user_id, lot_id) is True

    assert await _lot_exists(connection, lot_id) is False
    assert await _lot_exists(connection, kept_id) is True


# 他人の在庫は消さずに False を返し、存在しない在庫 ID も False を返す。
async def test_delete_ignores_other_users_or_missing_lot(connection: Connection) -> None:
    owner = await _insert_user(connection)
    other = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, owner, tea_id)
    repository = _repository(connection)

    assert await repository.delete(other, lot_id) is False
    assert await repository.delete(owner, uuid4()) is False
    assert await _lot_exists(connection, lot_id) is True


# 在庫を消すと、その在庫を指す brew_log_lots の行は一緒に消え（on delete cascade）、
# brew_logs の行（淹れた記録そのもの）は残る。
async def test_delete_keeps_brew_logs_and_drops_brew_log_lots(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    tea_id = await _insert_tea(connection, form="leaf")
    lot_id = await _insert_leaf_lot(connection, user_id, tea_id)
    brew_id = await _insert_brew(connection, user_id, tea_id, lot_id)

    assert await _repository(connection).delete(user_id, lot_id) is True

    assert await _brew_rows(connection, brew_id) == (1, 0)


# ---- get_tea_form ----


# 共有の茶葉と本人専用の茶葉は形態を返し、他人専用・存在しない茶葉は None を返す。
async def test_get_tea_form_respects_visibility(connection: Connection) -> None:
    user_id = await _insert_user(connection)
    other = await _insert_user(connection)
    shared_leaf = await _insert_tea(connection, form="leaf")
    own_teabag = await _insert_tea(connection, form="teabag", owner=user_id)
    others_leaf = await _insert_tea(connection, form="leaf", owner=other)
    repository = _repository(connection)

    assert await repository.get_tea_form(user_id, shared_leaf) == "leaf"
    assert await repository.get_tea_form(user_id, own_teabag) == "teabag"
    assert await repository.get_tea_form(user_id, others_leaf) is None
    assert await repository.get_tea_form(user_id, uuid4()) is None
