"""カメラ登録の確定（POST /registrations/confirm）のユースケース（issue #28）。"""

from dataclasses import replace
from uuid import UUID

from server.modules.inventory.application.add_lot import add_lot
from server.modules.inventory.domain.lot import Lot, NewLotRequest
from server.modules.inventory.domain.registration import NewTeaFromDraft
from server.modules.inventory.ports import LotRepository, SharedTeaRegistrar


async def confirm_registration(
    user_id: UUID,
    tea: UUID | NewTeaFromDraft,
    lot: NewLotRequest,
    *,
    lots: LotRepository,
    shared_teas: SharedTeaRegistrar,
) -> Lot:
    """選んだ茶葉、または新しく作る共有の茶葉に、在庫を1件作る。

    新しい茶葉と在庫は呼び出し元の同じトランザクションで作るので、
    在庫の入力が不正なら、作った茶葉も rollback で残らない。

    Parameters
    ----------
    user_id : UUID
        ログイン中のユーザーID。
    tea : UUID | NewTeaFromDraft
        選んだ既存の茶葉のID、または確認画面で確定した新しい茶葉。
    lot : NewLotRequest
        在庫の入力。tea_id はここで決めた茶葉に置き換える。
    lots : LotRepository
        在庫の repository。
    shared_teas : SharedTeaRegistrar
        共有の茶葉を作る出口。

    Returns
    -------
    Lot
        作った在庫。

    Raises
    ------
    TeaNotFound
        選んだ茶葉が見えない場合。
    InvalidLotInput
        在庫の入力が茶葉の形態と合わない場合。
    RegistrationOwnerNotFound
        新しい茶葉を作ろうとしたユーザーの public.users の行がない場合。
    """
    tea_id = tea if isinstance(tea, UUID) else await shared_teas.register(user_id, tea)
    return await add_lot(user_id, replace(lot, tea_id=tea_id), lots)
