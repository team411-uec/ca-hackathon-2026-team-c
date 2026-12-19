"""在庫を編集する（PATCH /lots/{lot_id}）のユースケース。飲み切り（finished: true）も含む。"""

from uuid import UUID

from server.modules.inventory.domain.lot import Lot, LotNotFound, LotPatch, apply_lot_patch
from server.modules.inventory.ports import LotRepository


async def update_lot(user_id: UUID, lot_id: UUID, patch: LotPatch, lots: LotRepository) -> Lot:
    """本人の在庫に変更を当てて保存する。飲み切りでも行は消さない。

    Parameters
    ----------
    user_id : UUID
        ログイン中のユーザーID。
    lot_id : UUID
        変更する在庫のID。
    patch : LotPatch
        変更の入力。
    lots : LotRepository
        在庫の repository。

    Returns
    -------
    Lot
        変更後の在庫。

    Raises
    ------
    LotNotFound
        在庫が存在しないか、他人の在庫の場合。
    InvalidLotInput
        入力が在庫の形態と合わない、または飲み切りの取り消しを送った場合。
    """
    lot = await lots.get(user_id, lot_id)
    if lot is None:
        raise LotNotFound
    updated = await lots.update(user_id, apply_lot_patch(lot, patch))
    if updated is None:
        raise LotNotFound
    return updated
