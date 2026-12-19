"""tips を1件返す（GET /tips/random）のユースケース。"""

from server.modules.inventory.domain.brew import Tip
from server.modules.inventory.ports import TipRepository


async def get_random_tip(tips: TipRepository) -> Tip | None:
    """承認済みの tips から1件を選んで返す。

    Parameters
    ----------
    tips : TipRepository
        tips を読むポート。

    Returns
    -------
    Tip | None
        選んだ tips。承認済みが1件もなければ None。
    """
    return await tips.pick_random_approved()
