"""PUT /teas/{tea_id}/rating のユースケース（issue #40）。"""

from uuid import UUID

from server.modules.catalog.domain.rating import Rating
from server.modules.catalog.domain.tea import TeaNotFound, is_visible_to
from server.modules.catalog.ports import RatingRepository, TeaRepository


async def rate_tea(
    user_id: UUID,
    tea_id: UUID,
    *,
    stars: int,
    memo: str | None,
    teas: TeaRepository,
    ratings: RatingRepository,
) -> Rating:
    """見える茶葉に、星（1〜3）とメモを保存する。ユーザー・茶葉ごとに1件で、付け直したら上書きする。

    Parameters
    ----------
    user_id : UUID
        認証済みユーザーのID。
    tea_id : UUID
        評価する茶葉のID。
    stars : int
        星の数（範囲の検証は呼び出し側の責務）。
    memo : str | None
        感想のメモ。省略できる。
    teas : TeaRepository
        茶葉の repository。
    ratings : RatingRepository
        星評価の repository。

    Returns
    -------
    Rating
        保存した星評価。

    Raises
    ------
    TeaNotFound
        茶葉が存在しないか、他人の専用茶葉のとき（両者を区別しない）。
    TeaOwnerNotFound
        user_id の public.users の行がまだないとき（ratings.upsert から伝わる）。
    """
    tea = await teas.get(tea_id)
    if tea is None or not is_visible_to(tea.owner_user_id, user_id):
        raise TeaNotFound
    return await ratings.upsert(user_id, tea_id, stars=stars, memo=memo)
