"""psycopgでusersテーブルを操作するPostgreSQLアダプタ。"""

from uuid import UUID

from psycopg.errors import ForeignKeyViolation

from server.modules.account.domain.user import User, UserNotFound
from server.shared.db import Connection


class PgUserRepository:
    """DB接続を受け取り、ユーザー行を安全に取得・初回作成する。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def get_or_create_user(self, user_id: UUID) -> User:
        """users行をIDで作成し、既存行があれば同じ行を返す。

        SQLはこのアダプタに閉じ込めてあり、別DBやテスト用repositoryへ差し替えられる。
        """
        try:
            await self._connection.execute(
                """
                INSERT INTO users (id, display_name, push_token, is_admin, created_at)
                VALUES (%s, NULL, NULL, FALSE, now())
                ON CONFLICT (id) DO NOTHING
                """,
                (user_id,),
            )
        except ForeignKeyViolation as error:
            # 有効期限内でもSupabase側で削除済みのユーザーは認証済み扱いにしない。
            raise UserNotFound from error
        cursor = await self._connection.execute(
            "SELECT id FROM users WHERE id = %s",
            (user_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise UserNotFound
        return User(id=row[0])
