"""在庫を見る（GET /lots）のユースケース。"""

from uuid import UUID

from server.modules.inventory.domain.lot import Lot
from server.modules.inventory.ports import LotRepository


async def list_lots(user_id: UUID, lots: LotRepository) -> list[Lot]:
    """本人の飲み切っていない在庫を返す。

    Parameters
    ----------
    user_id : UUID
        ログイン中のユーザーID。
    lots : LotRepository
        在庫の repository。

    Returns
    -------
    list[Lot]
        飲み切っていない在庫。
    """
    return await lots.list_active(user_id)
