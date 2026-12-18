"""POST /teas のユースケース（手入力で自分専用の茶葉を作る）。"""

from uuid import UUID

from server.modules.catalog.domain.tea import NewTea, Tea
from server.modules.catalog.ports import TeaRepository


async def create_private_tea(owner_user_id: UUID, draft: NewTea, *, teas: TeaRepository) -> Tea:
    """入力した値で、作った本人だけに見える茶葉を作る。

    手入力の作成では tea_edits・tea_field_sources に書かない。

    Parameters
    ----------
    owner_user_id : UUID
        認証済みユーザーのID。茶葉の所有者になる。
    draft : NewTea
        入力された茶葉の値（検証済み）。
    teas : TeaRepository
        茶葉の repository。

    Returns
    -------
    Tea
        作った茶葉。
    """
    return await teas.create_private(owner_user_id, draft)
