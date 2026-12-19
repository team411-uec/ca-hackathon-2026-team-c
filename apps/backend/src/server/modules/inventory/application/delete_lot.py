"""誤登録の在庫を消す（DELETE /lots/{lot_id}）のユースケース。"""

from uuid import UUID

from server.modules.inventory.domain.lot import LotNotFound
from server.modules.inventory.ports import LotRepository


async def delete_lot(user_id: UUID, lot_id: UUID, lots: LotRepository) -> None:
    """本人の在庫の行を消す。淹れた記録（brew_logs）は残る。

    Parameters
    ----------
    user_id : UUID
        ログイン中のユーザーID。
    lot_id : UUID
        消す在庫のID。
    lots : LotRepository
        在庫の repository。

    Raises
    ------
    LotNotFound
        在庫が存在しないか、他人の在庫の場合。
    """
    if not await lots.delete(user_id, lot_id):
        raise LotNotFound
