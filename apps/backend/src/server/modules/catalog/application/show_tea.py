"""GET /teas/{tea_id} のユースケース。"""

from uuid import UUID

from server.modules.catalog.domain.tea import Tea, TeaNotFound, is_visible_to
from server.modules.catalog.ports import TeaRepository


async def show_tea(viewer_id: UUID, tea_id: UUID, *, teas: TeaRepository) -> Tea:
    """閲覧者に見える茶葉を ID で1件返す。

    Parameters
    ----------
    viewer_id : UUID
        認証済みユーザーのID。
    tea_id : UUID
        見たい茶葉のID。
    teas : TeaRepository
        茶葉の repository。

    Returns
    -------
    Tea
        茶葉（teas の値だけ。自分用メモは重ねない）。

    Raises
    ------
    TeaNotFound
        茶葉が存在しないか、他人の専用茶葉のとき（両者を区別しない）。
    """
    tea = await teas.get(tea_id)
    if tea is None or not is_visible_to(tea.owner_user_id, viewer_id):
        raise TeaNotFound
    return tea
