"""catalog: RatingRepository の PostgreSQL 実装（issue #40）。"""

from uuid import UUID

from psycopg.errors import ForeignKeyViolation

from server.modules.catalog.domain.rating import Rating
from server.modules.catalog.domain.tea import TeaOwnerNotFound
from server.shared.db import Connection

_UPSERT = """
    insert into public.ratings (user_id, tea_id, stars, memo, updated_at)
    values (%(user_id)s, %(tea_id)s, %(stars)s, %(memo)s, now())
    on conflict (user_id, tea_id) do update
    set stars = excluded.stars, memo = excluded.memo, updated_at = excluded.updated_at
    returning stars, memo, updated_at
"""


class PgRatingRepository:
    """リクエストの接続を受け取り、星評価を保存・上書きする。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def upsert(self, user_id: UUID, tea_id: UUID, *, stars: int, memo: str | None) -> Rating:
        """ユーザー・茶葉ごとに1件になるよう ratings に保存し、保存した評価を返す。

        Parameters
        ----------
        user_id : UUID
            評価したユーザーのID。
        tea_id : UUID
            評価された茶葉のID。
        stars : int
            星の数。
        memo : str | None
            感想のメモ。

        Returns
        -------
        Rating
            保存した星評価。

        Raises
        ------
        TeaOwnerNotFound
            user_id の public.users の行がない（外部キー違反）。
        """
        try:
            cursor = await self._connection.execute(
                _UPSERT, {"user_id": user_id, "tea_id": tea_id, "stars": stars, "memo": memo}
            )
        except ForeignKeyViolation as error:
            raise TeaOwnerNotFound from error
        row = await cursor.fetchone()
        if row is None:  # pragma: no cover - insert ... returning は必ず1行返す
            raise RuntimeError("ratings への upsert が行を返さなかった")
        saved_stars, saved_memo, updated_at = row
        return Rating(
            user_id=user_id,
            tea_id=tea_id,
            stars=saved_stars,
            memo=saved_memo,
            updated_at=updated_at,
        )
