"""GET /teas?q= のユースケース（docs/spec.md の「茶葉を探す・手入力で登録」）。"""

from uuid import UUID

from server.modules.catalog.domain.tea import Tea, is_visible_to
from server.modules.catalog.ports import TeaRepository


async def search_teas(viewer_id: UUID, query: str | None, *, teas: TeaRepository) -> list[Tea]:
    """閲覧者に見える茶葉を、名前・メーカー・タグの部分一致で探す。

    Parameters
    ----------
    viewer_id : UUID
        認証済みユーザーのID。見える範囲（共有の茶葉と本人の専用茶葉）を決める。
    query : str | None
        検索語。前後の空白（全角を含む）を取り除き、空になれば絞り込まずに全件を返す。
    teas : TeaRepository
        茶葉の repository。

    Returns
    -------
    list[Tea]
        見える茶葉。並び順は repository が返した順（名前順）のまま。
    """
    normalized = query.strip() if query is not None else ""
    found = await teas.search_visible(viewer_id, normalized or None)
    # repository が誤って他人の専用茶葉を返しても、ここで取り除く
    return [tea for tea in found if is_visible_to(tea.owner_user_id, viewer_id)]
