"""psycopg で tips を読む、TipRepository のアダプタ。"""

from server.modules.inventory.domain.brew import Tip
from server.shared.db import Connection


class PgTipRepository:
    """リクエストの接続で tips を読む。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def pick_random_approved(self) -> Tip | None:
        """承認済みの tips から1件を無作為に選ぶ。

        Returns
        -------
        Tip | None
            選んだ tips。承認済みが1件もなければ None。
        """
        cursor = await self._connection.execute(
            "SELECT id, body FROM tips WHERE approved ORDER BY random() LIMIT 1"
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return Tip(id=row[0], body=row[1])
