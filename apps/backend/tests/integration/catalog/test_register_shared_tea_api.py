"""catalog の api.py の register_shared_tea の統合テスト（issue #28）。

カメラ登録の確定（inventory）が、同じトランザクションで catalog に共有の茶葉を作らせる入口。
api.py は出口のアダプタを使えない（import-linter の層の決まり）ので、書き込み先の repository は
呼び出し元（本番では main.py）が同じ接続で作って渡す。
ローカルの Supabase を共有しているので、テストごとに rollback して何も残さない。
"""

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


def test_register_shared_tea_saves_tea_and_edits_from_draft(database_url: str) -> None:
    # 確定した値で共有の茶葉を作り、下書きから直した項目だけを tea_edits に残して ID を返す。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.api import register_shared_tea

    user = uuid4()
    name = f"tok{uuid4().hex[:12]} アールグレイ"
    fields = {"name": name, "form": "teabag", "maker": "紅茶店", "pieces_per_package": 20}
    ai_draft = {"name": name, "form": "teabag", "maker": None, "pieces_per_package": 20}

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user)

        tea_id = await register_shared_tea(user, fields, ai_draft, teas=PgTeaRepository(connection))
        cursor = await connection.execute(
            "SELECT owner_user_id, name, maker, pieces_per_package FROM public.teas WHERE id = %s",
            (tea_id,),
        )
        tea_row = await cursor.fetchone()
        cursor = await connection.execute(
            "SELECT user_id, field_name, old_value, new_value FROM public.tea_edits"
            " WHERE tea_id = %s",
            (tea_id,),
        )

        assert tea_row == (None, name, "紅茶店", 20)
        assert await cursor.fetchall() == [(user, "maker", None, "紅茶店")]

    _run_in_rolled_back_transaction(database_url, scenario)


def test_register_shared_tea_without_users_row_raises_owner_not_found(database_url: str) -> None:
    # public.users の行がなければ、catalog の api.py が公開する TeaOwnerNotFound を送出する。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.api import TeaOwnerNotFound, register_shared_tea

    async def scenario(connection: Connection) -> None:
        with pytest.raises(TeaOwnerNotFound):
            await register_shared_tea(
                uuid4(), {"name": "ウバ", "form": "leaf"}, {}, teas=PgTeaRepository(connection)
            )

    _run_in_rolled_back_transaction(database_url, scenario)


def test_register_shared_tea_kept_draft_writes_no_history(database_url: str) -> None:
    # 下書きのまま確定したら、tea_edits には何も書かない。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.api import register_shared_tea

    user = uuid4()
    fields = {"name": f"tok{uuid4().hex[:12]} ダージリン", "form": "leaf"}

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user)

        tea_id = await register_shared_tea(
            user, fields, dict(fields), teas=PgTeaRepository(connection)
        )
        cursor = await connection.execute(
            "SELECT count(*) FROM public.tea_edits WHERE tea_id = %s", (tea_id,)
        )

        assert await cursor.fetchone() == (0,)

    _run_in_rolled_back_transaction(database_url, scenario)


def test_register_shared_tea_with_taken_jan_code_raises_jan_code_taken(database_url: str) -> None:
    # 共有の茶葉の JAN は重複できない（teas_shared_jan_code_key）。同じ JAN で作ろうとしたら、
    # DB のエラー（500）ではなく、catalog の api.py が公開する TeaJanCodeTaken を送出する。
    from server.modules.catalog.adapters.outbound.pg_tea_repository import PgTeaRepository
    from server.modules.catalog.api import TeaJanCodeTaken, register_shared_tea

    user = uuid4()
    jan_code = f"49{uuid4().int % 10**11:011d}"
    first = {"name": f"tok{uuid4().hex[:12]} アッサム", "form": "leaf", "jan_code": jan_code}
    second = {"name": f"tok{uuid4().hex[:12]} アッサム2", "form": "leaf", "jan_code": jan_code}

    async def scenario(connection: Connection) -> None:
        await _insert_user(connection, user)
        await register_shared_tea(user, first, {}, teas=PgTeaRepository(connection))

        with pytest.raises(TeaJanCodeTaken):
            await register_shared_tea(user, second, {}, teas=PgTeaRepository(connection))

    _run_in_rolled_back_transaction(database_url, scenario)
