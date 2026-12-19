"""psycopg で茶葉・在庫・淹れた記録を読み書きする、BrewRepository のアダプタ。"""

from datetime import datetime
from uuid import UUID

from server.modules.inventory.domain.brew import (
    BrewLotStock,
    BrewPlan,
    BrewTea,
    BrewToCancel,
    Cancellation,
    CancelLot,
    SavedBrew,
)
from server.modules.inventory.domain.brew_lot import BrewLot
from server.shared.db import Connection


class PgBrewRepository:
    """リクエストの接続（トランザクション）の中で、淹れる・取り消しの SQL を流す。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def find_tea(self, user_id: UUID, tea_id: UUID) -> BrewTea | None:
        """本人に見える茶葉（共有か本人専用）と、本人の蒸らし時間のメモを返す。

        Parameters
        ----------
        user_id : UUID
            淹れるユーザーのID。
        tea_id : UUID
            茶葉のID。

        Returns
        -------
        BrewTea | None
            茶葉。ない、または他人の専用の茶葉なら None。
        """
        cursor = await self._connection.execute(
            """
            SELECT t.id, t.name, t.maker, t.form, t.flavor_name, t.origin_country,
                   t.origin_region, t.description, t.brew_time_sec, t.leaf_g_per_cup, n.value
            FROM teas t
            LEFT JOIN user_tea_notes n
              ON n.tea_id = t.id AND n.user_id = %(user_id)s AND n.field_name = 'brew_time_sec'
            WHERE t.id = %(tea_id)s
              AND (t.owner_user_id IS NULL OR t.owner_user_id = %(user_id)s)
            """,
            {"user_id": user_id, "tea_id": tea_id},
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        return BrewTea(
            id=row[0],
            name=row[1],
            maker=row[2],
            form=row[3],
            flavor_name=row[4],
            origin_country=row[5],
            origin_region=row[6],
            description=row[7],
            recommended_brew_time_sec=row[8],
            recommended_grams_per_cup=row[9],
            noted_brew_time_sec=row[10],
        )

    async def lock_lots(self, user_id: UUID, tea_id: UUID) -> list[BrewLotStock]:
        """本人のその茶葉の、飲み切っていない在庫を行ロック（FOR UPDATE）して返す。

        Parameters
        ----------
        user_id : UUID
            淹れるユーザーのID。
        tea_id : UUID
            茶葉のID。

        Returns
        -------
        list[BrewLotStock]
            在庫の列。デッドロックを避けるため、ロックは在庫IDの順に取る。
        """
        cursor = await self._connection.execute(
            """
            SELECT id, opened_on, purchased_on, created_at,
                   remaining_g, remaining_count, grams_per_cup
            FROM inventory_lots
            WHERE user_id = %s AND tea_id = %s AND NOT finished
            ORDER BY id
            FOR UPDATE
            """,
            (user_id, tea_id),
        )
        return [
            BrewLotStock(
                lot=BrewLot(id=row[0], opened_on=row[1], purchased_on=row[2], created_at=row[3]),
                remaining_g=row[4],
                remaining_count=row[5],
                grams_per_cup=row[6],
            )
            for row in await cursor.fetchall()
        ]

    async def save_brew(self, plan: BrewPlan) -> SavedBrew:
        """淹れた記録と在庫ごとの量を追加し、在庫の残量・開封日を更新する。

        Parameters
        ----------
        plan : BrewPlan
            保存する記録と、減らしたあとの在庫。

        Returns
        -------
        SavedBrew
            追加した記録（ID と淹れた日時は DB が決める）。
        """
        cursor = await self._connection.execute(
            """
            INSERT INTO brew_logs (user_id, tea_id, cups, consumed_g, consumed_count)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, brewed_at
            """,
            (plan.user_id, plan.tea_id, plan.cups, plan.consumed_g, plan.consumed_count),
        )
        row = await cursor.fetchone()
        if row is None:
            raise RuntimeError("brew_logs の追加結果が返らなかった")
        brew_id, brewed_at = row
        async with self._connection.cursor() as many:
            await many.executemany(
                """
                INSERT INTO brew_log_lots (brew_id, lot_id, consumed_g, consumed_count)
                VALUES (%s, %s, %s, %s)
                """,
                [
                    (brew_id, usage.lot_id, usage.consumed_g, usage.consumed_count)
                    for usage in plan.usages
                ],
            )
            await many.executemany(
                """
                UPDATE inventory_lots
                SET remaining_g = %s, remaining_count = %s, opened_on = %s
                WHERE id = %s
                """,
                [
                    (lot.remaining_g, lot.remaining_count, lot.opened_on, lot.id)
                    for lot in plan.lots
                ],
            )
        return SavedBrew(
            id=brew_id,
            tea_id=plan.tea_id,
            cups=plan.cups,
            brewed_at=brewed_at,
            consumed_g=plan.consumed_g,
            consumed_count=plan.consumed_count,
        )

    async def lock_brew(self, user_id: UUID, brew_id: UUID) -> BrewToCancel | None:
        """本人の淹れた記録と、減らした在庫を行ロック（FOR UPDATE）して返す。

        Parameters
        ----------
        user_id : UUID
            取り消すユーザーのID。
        brew_id : UUID
            淹れた記録のID。

        Returns
        -------
        BrewToCancel | None
            記録と、減らした在庫の今の残量・全体量。ない、または他人の記録なら None。
        """
        cursor = await self._connection.execute(
            "SELECT id, canceled_at FROM brew_logs WHERE id = %s AND user_id = %s FOR UPDATE",
            (brew_id, user_id),
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        lots_cursor = await self._connection.execute(
            """
            SELECT l.id, b.consumed_g, b.consumed_count, l.remaining_g, l.remaining_count,
                   l.total_g, l.total_count, l.opened_on
            FROM brew_log_lots b
            JOIN inventory_lots l ON l.id = b.lot_id
            WHERE b.brew_id = %s
            ORDER BY l.id
            FOR UPDATE OF l
            """,
            (brew_id,),
        )
        return BrewToCancel(
            id=row[0],
            canceled_at=row[1],
            lots=[
                CancelLot(
                    lot_id=lot[0],
                    consumed_g=lot[1],
                    consumed_count=lot[2],
                    remaining_g=lot[3],
                    remaining_count=lot[4],
                    total_g=lot[5],
                    total_count=lot[6],
                    opened_on=lot[7],
                )
                for lot in await lots_cursor.fetchall()
            ],
        )

    async def save_cancellation(self, cancellation: Cancellation) -> datetime:
        """在庫の残量を戻し、記録に canceled_at を入れる。開封日は変えない。

        Parameters
        ----------
        cancellation : Cancellation
            取り消す記録と、戻したあとの在庫。

        Returns
        -------
        datetime
            記録に入れた canceled_at。
        """
        if cancellation.lots:
            async with self._connection.cursor() as many:
                await many.executemany(
                    """
                    UPDATE inventory_lots SET remaining_g = %s, remaining_count = %s
                    WHERE id = %s
                    """,
                    [(lot.remaining_g, lot.remaining_count, lot.id) for lot in cancellation.lots],
                )
        cursor = await self._connection.execute(
            "UPDATE brew_logs SET canceled_at = now() WHERE id = %s RETURNING canceled_at",
            (cancellation.brew_id,),
        )
        row = await cursor.fetchone()
        if row is None:
            raise RuntimeError("brew_logs の取り消し結果が返らなかった")
        canceled_at: datetime = row[0]
        return canceled_at
