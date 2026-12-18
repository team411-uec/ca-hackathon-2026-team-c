"""PostgreSQL の users repository 統合テスト。"""

import asyncio
from uuid import UUID, uuid4

import pytest
from psycopg import AsyncConnection

from server.modules.account.adapters.outbound.pg_user_repository import (
    PgUserRepository,
)
from server.modules.account.domain.user import UserNotFound
from server.shared.db import Connection

pytestmark = pytest.mark.integration


async def _insert_auth_user(connection: Connection, user_id: UUID) -> None:
    """usersの外部キー先となる匿名SupabaseユーザーをテストDBに用意する。"""
    await connection.execute(
        """
        INSERT INTO auth.users (id, aud, role, is_anonymous)
        VALUES (%s, 'authenticated', 'authenticated', TRUE)
        """,
        (user_id,),
    )


def test_repository_creates_users_row_on_first_request(database_url: str) -> None:
    # auth.usersに存在するIDを初回取得したとき、public.usersにも行が作られる。
    user_id = uuid4()

    async def check_creation() -> None:
        async with await AsyncConnection.connect(database_url) as connection:
            try:
                await _insert_auth_user(connection, user_id)
                repository = PgUserRepository(connection)

                user = await repository.get_or_create_user(user_id)
                cursor = await connection.execute(
                    "SELECT id FROM public.users WHERE id = %s",
                    (user_id,),
                )

                assert user.id == user_id
                assert await cursor.fetchone() == (user_id,)
            finally:
                # auth.users と public.users のテスト行をトランザクションごと破棄する。
                await connection.rollback()

    asyncio.run(check_creation())


def test_repository_does_not_duplicate_users_row_on_repeat_request(database_url: str) -> None:
    # 同じ認証ユーザーを2回取得してもpublic.usersの行は1つだけに保たれる。
    user_id = uuid4()

    async def check_idempotency() -> None:
        async with await AsyncConnection.connect(database_url) as connection:
            try:
                await _insert_auth_user(connection, user_id)
                repository = PgUserRepository(connection)

                first_user = await repository.get_or_create_user(user_id)
                second_user = await repository.get_or_create_user(user_id)
                cursor = await connection.execute(
                    "SELECT count(*) FROM public.users WHERE id = %s",
                    (user_id,),
                )

                assert second_user.id == first_user.id == user_id
                assert await cursor.fetchone() == (1,)
            finally:
                # 成功・失敗のどちらでもテスト用のauth.users行を残さない。
                await connection.rollback()

    asyncio.run(check_idempotency())


def test_repository_rejects_user_deleted_from_supabase_auth(database_url: str) -> None:
    # auth.usersに存在しないユーザーIDではusers行を作らず、認証済みユーザーなしとして扱う。
    user_id = uuid4()

    async def check_missing_auth_user() -> None:
        async with await AsyncConnection.connect(database_url) as connection:
            repository = PgUserRepository(connection)
            try:
                with pytest.raises(UserNotFound):
                    await repository.get_or_create_user(user_id)
            finally:
                # 外部キー違反で失敗状態になったトランザクションを必ず破棄する。
                await connection.rollback()

    asyncio.run(check_missing_auth_user())
