"""psycopgでusersテーブルを操作する暫定アダプタ。"""

from uuid import UUID

from server.modules.account.domain.user import User
from server.shared.db import Connection


class PostgresUserRepository:
    """DB接続を受け取り、ユーザー行を安全に取得・初回作成する。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def get_or_create_user(self, user_id: UUID) -> User:
        """users行をIDで作成し、既存行があれば同じ行を返す。

        SQLはこのアダプタに閉じ込めてあり、別DBやテスト用repositoryへ差し替えられる。
        """
        # 暫定: 列は docs/er.md を基準にしているため、#10 の migration 完了後に照合する。
        await self._connection.execute(
            """
            INSERT INTO users (id, display_name, push_token, is_admin, created_at)
            VALUES (%s, NULL, NULL, FALSE, now())
            ON CONFLICT (id) DO NOTHING
            """,
            (user_id,),
        )
        cursor = await self._connection.execute(
            "SELECT id FROM users WHERE id = %s",
            (user_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise RuntimeError("User row was not found after get-or-create")
        return User(id=row[0])
