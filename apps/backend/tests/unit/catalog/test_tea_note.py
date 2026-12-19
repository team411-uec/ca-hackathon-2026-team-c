"""catalog: 自分用メモ（user_tea_notes）の項目・値の検証（issue #44）。"""

import pytest


# rarity は 1〜3 の整数で、文字列にして返す
@pytest.mark.parametrize("value", [1, 2, 3])
def test_validate_rarity_accepts_values_in_range(value: int) -> None:
    from server.modules.catalog.domain.tea_note import validate_note_value

    assert validate_note_value("rarity", value) == str(value)


@pytest.mark.parametrize("value", [0, 4, -1, True, "2", 1.5])
def test_validate_rarity_rejects_out_of_range_or_wrong_type(value: object) -> None:
    from server.modules.catalog.domain.tea_note import InvalidNoteValue, validate_note_value

    with pytest.raises(InvalidNoteValue):
        validate_note_value("rarity", value)


# brew_time_sec は 1以上の整数
@pytest.mark.parametrize("value", [1, 180, 2**31 - 1])
def test_validate_brew_time_sec_accepts_positive_integers(value: int) -> None:
    from server.modules.catalog.domain.tea_note import validate_note_value

    assert validate_note_value("brew_time_sec", value) == str(value)


@pytest.mark.parametrize("value", [0, -1, True, "180", 1.5])
def test_validate_brew_time_sec_rejects_nonpositive_or_wrong_type(value: object) -> None:
    from server.modules.catalog.domain.tea_note import InvalidNoteValue, validate_note_value

    with pytest.raises(InvalidNoteValue):
        validate_note_value("brew_time_sec", value)


# mouthfeel・comment は自由な文字列（NULは拒否）
@pytest.mark.parametrize("field_name", ["mouthfeel", "comment"])
def test_validate_text_fields_accept_strings(field_name: str) -> None:
    from server.modules.catalog.domain.tea_note import validate_note_value

    assert validate_note_value(field_name, "すっきり") == "すっきり"


@pytest.mark.parametrize("field_name", ["mouthfeel", "comment"])
def test_validate_text_fields_reject_non_strings(field_name: str) -> None:
    from server.modules.catalog.domain.tea_note import InvalidNoteValue, validate_note_value

    with pytest.raises(InvalidNoteValue):
        validate_note_value(field_name, 123)


@pytest.mark.parametrize("field_name", ["mouthfeel", "comment"])
def test_validate_text_fields_reject_nul_character(field_name: str) -> None:
    from server.modules.catalog.domain.tea_note import InvalidNoteValue, validate_note_value

    with pytest.raises(InvalidNoteValue):
        validate_note_value(field_name, "a\x00b")


# NOTEABLE_FIELDS にない項目名は拒否する
def test_validate_rejects_unknown_field_name() -> None:
    from server.modules.catalog.domain.tea_note import UnknownNoteField, validate_note_value

    with pytest.raises(UnknownNoteField):
        validate_note_value("name", "変えたい")
