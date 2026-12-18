"""淹れた記録を取り消す（DELETE /brews/{brew_id}）のユースケース。sequences.md の 3-2。"""

from uuid import UUID

from server.modules.inventory.domain.brew import (
    BrewAlreadyCanceled,
    BrewNotFound,
    Cancellation,
    CancelResult,
)
from server.modules.inventory.domain.brew_planning import plan_cancellation
from server.modules.inventory.ports import BrewRepository


async def cancel_brew(user_id: UUID, brew_id: UUID, *, brews: BrewRepository) -> CancelResult:
    """淹れた記録を取り消し、減らした量を在庫に戻す（全体量は超えない）。

    在庫が消えていて戻す先がなければ、記録に canceled_at だけを入れる。

    Parameters
    ----------
    user_id : UUID
        取り消すユーザーのID。
    brew_id : UUID
        取り消す淹れた記録のID。
    brews : BrewRepository
        記録と在庫を読み書きするポート。

    Returns
    -------
    CancelResult
        記録のID、取り消した日時、戻したあとの在庫。

    Raises
    ------
    BrewNotFound
        記録がない、または他人の記録の場合。
    BrewAlreadyCanceled
        記録が取り消し済みの場合。
    """
    brew = await brews.lock_brew(user_id, brew_id)
    if brew is None:
        raise BrewNotFound
    if brew.canceled_at is not None:
        raise BrewAlreadyCanceled
    lots = plan_cancellation(brew)
    canceled_at = await brews.save_cancellation(Cancellation(brew_id=brew.id, lots=lots))
    return CancelResult(brew_id=brew.id, canceled_at=canceled_at, lots=lots)
