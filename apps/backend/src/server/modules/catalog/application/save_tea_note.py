"""PUT /teas/{tea_id}/notes のユースケース（issue #44）。"""

from uuid import UUID

from server.modules.catalog.domain.tea import TeaNotFound, is_visible_to
from server.modules.catalog.domain.tea_note import validate_note_value
from server.modules.catalog.ports import TeaNoteRepository, TeaRepository


async def save_tea_note(
    user_id: UUID,
    tea_id: UUID,
    field_name: str,
    value: object,
    *,
    teas: TeaRepository,
    notes: TeaNoteRepository,
) -> None:
    """見える茶葉に、自分用メモを1項目保存する。既にあれば上書きする。

    Parameters
    ----------
    user_id : UUID
        認証済みユーザーのID。
    tea_id : UUID
        メモを付ける茶葉のID。
    field_name : str
        メモの項目名。
    value : object
        保存したい値。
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
    InvalidNoteValue
        value の型・範囲が項目に合わないとき。
    """
    tea = await teas.get(tea_id)
    if tea is None or not is_visible_to(tea.owner_user_id, user_id):
        raise TeaNotFound
    stored_value = validate_note_value(field_name, value)
    await notes.set(user_id, tea_id, field_name, stored_value)
