"""在庫を追加する（POST /lots）のユースケース。"""

from uuid import UUID

from server.modules.inventory.domain.lot import Lot, NewLotRequest, TeaNotFound, build_new_lot
from server.modules.inventory.ports import LotRepository


async def add_lot(user_id: UUID, request: NewLotRequest, lots: LotRepository) -> Lot:
    """見える茶葉（共有か本人専用）に在庫を1件追加する。

    Parameters
    ----------
    user_id : UUID
        ログイン中のユーザーID。
    request : NewLotRequest
        追加の入力。
    lots : LotRepository
        在庫の repository。

    Returns
    -------
    Lot
        追加した在庫。

    Raises
    ------
    TeaNotFound
        茶葉が存在しないか、他人専用の茶葉の場合。
    InvalidLotInput
        入力が茶葉の形態と合わない場合。
    """
    form = await lots.get_tea_form(user_id, request.tea_id)
    if form is None:
        raise TeaNotFound
    return await lots.add(user_id, build_new_lot(form, request))
