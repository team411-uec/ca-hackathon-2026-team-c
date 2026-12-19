"""紅茶を入れる（POST /teas/{tea_id}/brews）のユースケース。sequences.md の 3-1。"""

from uuid import UUID

from server.modules.inventory.domain.brew import BrewResult, OutOfStock, TeaNotFound
from server.modules.inventory.domain.brew_planning import plan_brew, resolve_brew_time
from server.modules.inventory.ports import BrewRepository, Clock, TipRepository


async def brew_tea(
    user_id: UUID,
    tea_id: UUID,
    cups: int,
    *,
    brews: BrewRepository,
    tips: TipRepository,
    clock: Clock,
) -> BrewResult:
    """淹れた記録を追加して在庫を減らし、蒸らし時間・茶葉情報・tips を返す。

    Parameters
    ----------
    user_id : UUID
        淹れたユーザーのID。
    tea_id : UUID
        淹れた茶葉のID。
    cups : int
        淹れた杯数（1以上）。
    brews : BrewRepository
        茶葉・在庫・記録を読み書きするポート。
    tips : TipRepository
        tips を読むポート。
    clock : Clock
        開封日に使う今日の日付を返すポート。

    Returns
    -------
    BrewResult
        追加した記録、減らした在庫の減らしたあとの値、蒸らし時間、茶葉情報、tips。

    Raises
    ------
    TeaNotFound
        茶葉がない、または他人の専用の茶葉の場合。
    OutOfStock
        本人の在庫がない、または杯数分に足りない場合。
    GramsPerCupUnknown
        リーフの1杯分の量が分からない場合。
    """
    tea = await brews.find_tea(user_id, tea_id)
    if tea is None:
        raise TeaNotFound
    lots = await brews.lock_lots(user_id, tea_id)
    if not lots:
        raise OutOfStock
    plan = plan_brew(user_id, tea, lots, cups, clock.today())
    saved = await brews.save_brew(plan)
    tip = await tips.pick_random_approved()
    return BrewResult(
        brew=saved,
        lots=plan.lots,
        brew_time_sec=resolve_brew_time(tea),
        tea=tea,
        tip=tip,
    )
