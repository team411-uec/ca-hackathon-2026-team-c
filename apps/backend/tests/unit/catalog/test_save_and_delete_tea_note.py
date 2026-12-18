"""save_tea_note・delete_tea_note のユースケース（issue #44）のテスト。偽の repository を使う。

未実装のモジュールは各テストの中で import する（収集エラーでほかのテストを止めないため）。
"""

import asyncio
from uuid import UUID

import pytest

from tests.fakes.catalog import FakeTeaRepository, make_tea

ME = UUID("11111111-1111-4111-8111-111111111111")
OTHER = UUID("22222222-2222-4222-8222-222222222222")


class FakeTeaNoteRepository:
    def __init__(self) -> None:
        self.set_calls: list[tuple[UUID, UUID, str, str]] = []
        self.delete_calls: list[tuple[UUID, UUID, str]] = []

    async def set(self, user_id: UUID, tea_id: UUID, field_name: str, value: str) -> None:
        self.set_calls.append((user_id, tea_id, field_name, value))

    async def delete(self, user_id: UUID, tea_id: UUID, field_name: str) -> None:
        self.delete_calls.append((user_id, tea_id, field_name))


def test_save_tea_note_stores_the_validated_value_for_a_visible_tea() -> None:
    # 見える茶葉には、検証済みの値をそのユーザーのメモとして保存する。
    from server.modules.catalog.application.save_tea_note import save_tea_note

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    asyncio.run(save_tea_note(ME, tea.id, "rarity", 2, teas=teas, notes=notes))

    assert notes.set_calls == [(ME, tea.id, "rarity", "2")]


def test_save_tea_note_raises_tea_not_found_for_unknown_tea() -> None:
    # 存在しない茶葉にはメモを付けられない。
    from server.modules.catalog.application.save_tea_note import save_tea_note
    from server.modules.catalog.domain.tea import TeaNotFound

    teas = FakeTeaRepository()
    notes = FakeTeaNoteRepository()

    with pytest.raises(TeaNotFound):
        asyncio.run(save_tea_note(ME, UUID(int=0), "rarity", 2, teas=teas, notes=notes))
    assert notes.set_calls == []


def test_save_tea_note_raises_tea_not_found_for_others_private_tea() -> None:
    # 他人の専用茶葉にもメモを付けられない。
    from server.modules.catalog.application.save_tea_note import save_tea_note
    from server.modules.catalog.domain.tea import TeaNotFound

    teas = FakeTeaRepository([make_tea(name="他人のブレンド", owner_user_id=OTHER)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    with pytest.raises(TeaNotFound):
        asyncio.run(save_tea_note(ME, tea.id, "rarity", 2, teas=teas, notes=notes))
    assert notes.set_calls == []


def test_save_tea_note_does_not_store_an_invalid_value() -> None:
    # 値が不正なら保存せず、エラーをそのまま伝える。
    from server.modules.catalog.application.save_tea_note import save_tea_note
    from server.modules.catalog.domain.tea_note import InvalidNoteValue

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    with pytest.raises(InvalidNoteValue):
        asyncio.run(save_tea_note(ME, tea.id, "rarity", 99, teas=teas, notes=notes))
    assert notes.set_calls == []


def test_delete_tea_note_removes_the_note_for_a_visible_tea() -> None:
    # 見える茶葉のメモは、本人の分を消せる。
    from server.modules.catalog.application.delete_tea_note import delete_tea_note

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    asyncio.run(delete_tea_note(ME, tea.id, "rarity", teas=teas, notes=notes))

    assert notes.delete_calls == [(ME, tea.id, "rarity")]


def test_delete_tea_note_raises_tea_not_found_for_others_private_tea() -> None:
    # 他人の専用茶葉のメモは消せない（本人のメモでも茶葉自体が見えなければ消せない）。
    from server.modules.catalog.application.delete_tea_note import delete_tea_note
    from server.modules.catalog.domain.tea import TeaNotFound

    teas = FakeTeaRepository([make_tea(name="他人のブレンド", owner_user_id=OTHER)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    with pytest.raises(TeaNotFound):
        asyncio.run(delete_tea_note(ME, tea.id, "rarity", teas=teas, notes=notes))
    assert notes.delete_calls == []


def test_delete_tea_note_raises_unknown_note_field_for_unknown_field_name() -> None:
    # メモに使えない項目名を消そうとしたら拒否する。
    from server.modules.catalog.application.delete_tea_note import delete_tea_note
    from server.modules.catalog.domain.tea_note import UnknownNoteField

    teas = FakeTeaRepository([make_tea(name="キーマン", owner_user_id=None)])
    [tea] = teas.teas.values()
    notes = FakeTeaNoteRepository()

    with pytest.raises(UnknownNoteField):
        asyncio.run(delete_tea_note(ME, tea.id, "name", teas=teas, notes=notes))
    assert notes.delete_calls == []
