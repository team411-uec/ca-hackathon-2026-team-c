"""catalog: TeaNoteRepository の PostgreSQL 実装（issue #44）。"""

from uuid import UUID

from server.shared.db import Connection

_SET = """
    insert into public.user_tea_notes (user_id, tea_id, field_name, value, updated_at)
    values (%(user_id)s, %(tea_id)s, %(field_name)s, %(value)s, now())
    on conflict (user_id, tea_id, field_name) do update
    set value = excluded.value, updated_at = excluded.updated_at
"""

_DELETE = """
    delete from public.user_tea_notes
    where user_id = %(user_id)s and tea_id = %(tea_id)s and field_name = %(field_name)s
"""


class PgTeaNoteRepository:
    """リクエストの接続を受け取り、自分用メモを保存・削除する。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def set(self, user_id: UUID, tea_id: UUID, field_name: str, value: str) -> None:
        """同じユーザー・茶葉・項目のメモがあれば上書きする。"""
        await self._connection.execute(
            _SET, {"user_id": user_id, "tea_id": tea_id, "field_name": field_name, "value": value}
        )

    async def delete(self, user_id: UUID, tea_id: UUID, field_name: str) -> None:
        """メモを削除する。もともと無くてもエラーにしない。"""
        await self._connection.execute(
            _DELETE, {"user_id": user_id, "tea_id": tea_id, "field_name": field_name}
        )
