"""catalog: TeaRepository の psycopg 実装（issue #72）。"""

from server.modules.catalog.domain.tea import Tea
from server.shared.db import Connection

_FIND_BY_JAN_QUERY = """
    select id, name, maker, jan_code, form
    from teas
    where jan_code = %(jan_code)s and owner_user_id is null
"""


class PgTeaRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def find_by_jan(self, jan_code: str) -> Tea | None:
        cursor = await self._connection.execute(_FIND_BY_JAN_QUERY, {"jan_code": jan_code})
        row = await cursor.fetchone()
        if row is None:
            return None
        id_, name, maker, found_jan_code, form = row
        return Tea(id=id_, name=name, maker=maker, jan_code=found_jan_code, form=form)
