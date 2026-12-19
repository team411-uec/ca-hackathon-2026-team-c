"""カメラ登録の確定で、新しい共有の茶葉を作るユースケース（issue #28）。"""

from collections.abc import Mapping
from uuid import UUID

from server.modules.catalog.domain.tea import NewTea, Tea, draft_edits
from server.modules.catalog.ports import SharedTeaWriter


async def register_shared_tea(
    user_id: UUID, confirmed: NewTea, ai_draft: Mapping[str, object], *, teas: SharedTeaWriter
) -> Tea:
    """確定した値で共有の茶葉を作り、下書きから直した項目を user_id の編集として残す。

    Parameters
    ----------
    user_id : UUID
        登録したユーザーのID。
    confirmed : NewTea
        確認画面で確定した茶葉の値（検証済み）。
    ai_draft : Mapping[str, object]
        analyze が返した下書き。なければ空。
    teas : SharedTeaWriter
        共有の茶葉を書く repository。

    Returns
    -------
    Tea
        作った茶葉。

    Raises
    ------
    TeaOwnerNotFound
        user_id の public.users の行がない。
    """
    return await teas.create_shared(user_id, confirmed, draft_edits(ai_draft, confirmed))
