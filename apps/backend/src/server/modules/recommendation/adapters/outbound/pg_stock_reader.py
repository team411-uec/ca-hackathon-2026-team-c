"""おすすめの入力にする在庫を、inventory_lots と teas から読む PostgreSQL アダプタ。

docs/backend.md のとおり、recommendation は他のモジュールのテーブルを読むだけで、書き込まない。
"""

from uuid import UUID

from server.modules.recommendation.domain.rule_based import StockedLot
from server.shared.db import Connection

# リーフの残り杯数は、在庫の1杯分の量、なければ茶葉の推奨量で割る。どちらもなければ NULL。
# 1杯分の量がごく小さいと int を超えて DB のエラーになるので、int の上限で抑える
# （least は NULL を無視して上限を返すので使わない）
_SELECT = """
SELECT
  lots.tea_id,
  teas.name,
  lots.opened_on,
  CASE
    WHEN lots.remaining_count IS NOT NULL THEN lots.remaining_count
    ELSE (
      SELECT CASE WHEN cups > 2147483647 THEN 2147483647 ELSE cups::int END
      FROM (
        SELECT floor(lots.remaining_g / coalesce(lots.grams_per_cup, teas.leaf_g_per_cup)) AS cups
      ) AS leaf
    )
  END AS remaining_cups,
  teas.brew_temp_c,
  teas.brew_time_sec
FROM public.inventory_lots AS lots
JOIN public.teas AS teas ON teas.id = lots.tea_id
WHERE lots.user_id = %s AND NOT lots.finished
ORDER BY lots.created_at, lots.id
"""


class PgStockReader:
    """StockReader の PostgreSQL 実装。"""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    async def list_stock(self, user_id: UUID) -> list[StockedLot]:
        """ユーザーの飲み切っていない在庫を返す。"""
        cursor = await self._connection.execute(_SELECT, (user_id,))
        return [
            StockedLot(
                tea_id=tea_id,
                tea_name=name,
                opened_on=opened_on,
                remaining_cups=remaining_cups,
                brew_temp_c=brew_temp_c,
                brew_time_sec=brew_time_sec,
            )
            for tea_id, name, opened_on, remaining_cups, brew_temp_c, brew_time_sec in (
                await cursor.fetchall()
            )
        ]
