"""JAN コードから閲覧できる茶葉を検索する。"""

from server.shared.db import Connection

_QUERY = """
    select id
    from teas
    where jan_code = %(jan_code)s
      and (owner_user_id is null or owner_user_id = %(user_id)s)
    order by (owner_user_id is null) desc, id
    limit 1
"""


async def find_tea_by_jan(db: Connection, *, jan_code: str, user_id: str) -> str | None:
    """JAN が完全一致する、利用者が閲覧できる茶葉を返す。

    Parameters
    ----------
    db : Connection
        リクエストで使用している DB 接続。
    jan_code : str
        検索する JAN コード。
    user_id : str
        検索する利用者の ID。

    Returns
    -------
    str or None
        一致した茶葉の ID。一致が複数ある場合は共有の茶葉を優先する。
        閲覧できる一致がなければ None。
    """
    cursor = await db.execute(_QUERY, {"jan_code": jan_code, "user_id": user_id})
    row = await cursor.fetchone()
    return str(row[0]) if row is not None else None
