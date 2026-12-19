"""自分用メモ（user_tea_notes）の項目と値の検証（docs/spec.md「茶葉情報の編集」・issue #44）。"""

NOTEABLE_FIELDS = ("mouthfeel", "rarity", "brew_time_sec", "comment")

_INT_FIELD_RANGES = {
    "rarity": (1, 3),
    "brew_time_sec": (1, None),
}


class UnknownNoteField(Exception):
    """自分用メモに保存できない項目名のとき（NOTEABLE_FIELDS にない）。"""


class InvalidNoteValue(ValueError):
    """項目に対して値の型・範囲が不正なとき。"""


def validate_note_value(field_name: str, value: object) -> str:
    """自分用メモの値を検証し、保存用の文字列にする。

    Parameters
    ----------
    field_name : str
        メモの項目名。NOTEABLE_FIELDS のいずれかでなければならない。
    value : object
        保存したい値。rarity・brew_time_sec は整数、mouthfeel・comment は文字列。

    Returns
    -------
    str
        user_tea_notes.value に保存する文字列。

    Raises
    ------
    UnknownNoteField
        field_name が NOTEABLE_FIELDS にない。
    InvalidNoteValue
        値の型が項目に合わない、または範囲外。
    """
    if field_name not in NOTEABLE_FIELDS:
        raise UnknownNoteField(field_name)

    if field_name in _INT_FIELD_RANGES:
        if not isinstance(value, int) or isinstance(value, bool):
            raise InvalidNoteValue(f"{field_name} は整数にしてください")
        minimum, maximum = _INT_FIELD_RANGES[field_name]
        if value < minimum or (maximum is not None and value > maximum):
            raise InvalidNoteValue(f"{field_name} の範囲外の値です: {value}")
        return str(value)

    if not isinstance(value, str):
        raise InvalidNoteValue(f"{field_name} は文字列にしてください")
    if "\x00" in value:
        raise InvalidNoteValue("text must not contain NUL characters")
    return value
