"""psycopg で在庫（inventory_lots）を読み書きする PostgreSQL アダプタ。"""

from typing import Any
from uuid import UUID

from server.modules.inventory.domain.lot import Lot, NewLot
from server.shared.db import Connection

# 在庫の列と、茶葉（teas）の名前・形態。lots・teas の別名で読む
_LOT_COLUMNS = """
    lots.id, lots.tea_id, teas.name, teas.form,
    lots.total_g, lots.remaining_g, lots.grams_per_cup,
    lots.total_count, lots.remaining_count,
    lots.container, lots.purchased_on, lots.opened_on, lots.finished, lots.created_at
"""


def _to_lot(row: tuple[Any, ...]) -> Lot:
    """SELECT {_LOT_COLUMNS} の1行を Lot にする。"""
    return Lot(
        id=row[0],
        tea_id=row[1],
        tea_name=row[2],
        form=row[3],
        total_g=row[4],
        remaining_g=row[5],
        grams_per_cup=row[6],
        total_count=row[7],
        remaining_count=row[8],
        container=row[9],
        purchased_on=row[10],
        opened_on=row[11],
        finished=row[12],
        created_at=row[13],
    )


class PgLotRepository:
    """DB 接続を受け取り、本人の在庫だけを読み書きする。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def get(self, user_id: UUID, lot_id: UUID) -> Lot | None:
        """本人の在庫を1件、行ロックを取って返す。存在しないか他人の在庫なら None を返す。

        変更（PATCH）の前に読み、まるごと書き戻すので、FOR UPDATE で在庫の行をロックする。
        ロックしないと、同時に淹れた記録（POST /teas/{id}/brews）が減らした残量を、
        上書きで消してしまう。
        """
        cursor = await self._connection.execute(
            f"""
            SELECT {_LOT_COLUMNS}
            FROM public.inventory_lots AS lots
            JOIN public.teas AS teas ON teas.id = lots.tea_id
            WHERE lots.id = %s AND lots.user_id = %s
            FOR UPDATE OF lots
            """,
            (lot_id, user_id),
        )
        row = await cursor.fetchone()
        return None if row is None else _to_lot(row)

    async def list_active(self, user_id: UUID) -> list[Lot]:
        """本人の飲み切っていない在庫を、作成順に返す。"""
        cursor = await self._connection.execute(
            f"""
            SELECT {_LOT_COLUMNS}
            FROM public.inventory_lots AS lots
            JOIN public.teas AS teas ON teas.id = lots.tea_id
            WHERE lots.user_id = %s AND NOT lots.finished
            ORDER BY lots.created_at, lots.id
            """,
            (user_id,),
        )
        return [_to_lot(row) for row in await cursor.fetchall()]

    async def add(self, user_id: UUID, new_lot: NewLot) -> Lot:
        """在庫を1件作り、茶葉の名前・形態を付けて返す。"""
        cursor = await self._connection.execute(
            f"""
            WITH lots AS (
              INSERT INTO public.inventory_lots
                (user_id, tea_id, total_g, remaining_g, grams_per_cup,
                 total_count, remaining_count, container, purchased_on, opened_on)
              VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
              RETURNING *
            )
            SELECT {_LOT_COLUMNS}
            FROM lots JOIN public.teas AS teas ON teas.id = lots.tea_id
            """,
            (
                user_id,
                new_lot.tea_id,
                new_lot.total_g,
                new_lot.remaining_g,
                new_lot.grams_per_cup,
                new_lot.total_count,
                new_lot.remaining_count,
                new_lot.container,
                new_lot.purchased_on,
                new_lot.opened_on,
            ),
        )
        row = await cursor.fetchone()
        if row is None:
            msg = "追加した在庫を読み出せませんでした"
            raise RuntimeError(msg)
        return _to_lot(row)

    async def update(self, user_id: UUID, lot: Lot) -> Lot | None:
        """本人の在庫の値を上書きする。茶葉と作成日時は変えない。他人の在庫なら None を返す。"""
        cursor = await self._connection.execute(
            f"""
            WITH lots AS (
              UPDATE public.inventory_lots
              SET total_g = %s, remaining_g = %s, grams_per_cup = %s,
                  total_count = %s, remaining_count = %s,
                  container = %s, purchased_on = %s, opened_on = %s, finished = %s
              WHERE id = %s AND user_id = %s
              RETURNING *
            )
            SELECT {_LOT_COLUMNS}
            FROM lots JOIN public.teas AS teas ON teas.id = lots.tea_id
            """,
            (
                lot.total_g,
                lot.remaining_g,
                lot.grams_per_cup,
                lot.total_count,
                lot.remaining_count,
                lot.container,
                lot.purchased_on,
                lot.opened_on,
                lot.finished,
                lot.id,
                user_id,
            ),
        )
        row = await cursor.fetchone()
        return None if row is None else _to_lot(row)

    async def delete(self, user_id: UUID, lot_id: UUID) -> bool:
        """本人の在庫の行を消す。消したら True、他人の在庫・存在しない在庫なら False を返す。

        brew_log_lots の行は外部キーの on delete cascade で消え、brew_logs は残る。
        """
        cursor = await self._connection.execute(
            "DELETE FROM public.inventory_lots WHERE id = %s AND user_id = %s RETURNING id",
            (lot_id, user_id),
        )
        return await cursor.fetchone() is not None

    async def get_tea_form(self, user_id: UUID, tea_id: UUID) -> str | None:
        """共有の茶葉か本人専用の茶葉なら形態を返し、それ以外は None を返す。"""
        cursor = await self._connection.execute(
            """
            SELECT form FROM public.teas
            WHERE id = %s AND (owner_user_id IS NULL OR owner_user_id = %s)
            """,
            (tea_id, user_id),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        form: str = row[0]
        return form
