"""DELETE /teas/{tea_id}/notes/{field_name} のユースケース（issue #44）。"""

from uuid import UUID

from server.modules.catalog.domain.tea import TeaNotFound, is_visible_to
from server.modules.catalog.domain.tea_note import NOTEABLE_FIELDS, UnknownNoteField
from server.modules.catalog.ports import TeaNoteRepository, TeaRepository


async def delete_tea_note(
    user_id: UUID,
    tea_id: UUID,
    field_name: str,
    *,
    teas: TeaRepository,
    notes: TeaNoteRepository,
) -> None:
    """見える茶葉から、自分用メモを1項目消す。もともと無くてもエラーにしない。

    Parameters
    ----------
    user_id : UUID
        認証済みユーザーのID。
    tea_id : UUID
        メモを消す茶葉のID。
    field_name : str
        消すメモの項目名。
    teas : TeaRepository
        茶葉の repository。
    notes : TeaNoteRepository
        自分用メモの repository。

    Raises
    ------
    TeaNotFound
        茶葉が存在しないか、他人の専用茶葉のとき。
    UnknownNoteField
        field_name がメモに使える項目にないとき。
    """
    tea = await teas.get(tea_id)
    if tea is None or not is_visible_to(tea.owner_user_id, user_id):
        raise TeaNotFound
    if field_name not in NOTEABLE_FIELDS:
        raise UnknownNoteField(field_name)
    await notes.delete(user_id, tea_id, field_name)
