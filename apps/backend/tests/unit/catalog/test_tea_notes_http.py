"""PUT /v1/teas/{tea_id}/notes・DELETE /v1/teas/{tea_id}/notes/{field_name} の HTTP レベルのテスト。

issue #44。
"""

import dataclasses
from collections.abc import AsyncIterator, Iterator
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.catalog.ports import CatalogAdapters
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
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


@dataclasses.dataclass
class NotesApi:
    client: TestClient
    teas: FakeTeaRepository
    notes: FakeTeaNoteRepository


@pytest.fixture
def api() -> Iterator[NotesApi]:
    test_app = create_app()
    teas = FakeTeaRepository()
    notes = FakeTeaNoteRepository()
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: teas,
        "notes": lambda _connection: notes,
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: ME

    with TestClient(test_app) as client:
        yield NotesApi(client=client, teas=teas, notes=notes)


def test_put_notes_saves_the_value_for_the_authenticated_user(api: NotesApi) -> None:
    # 認証済みユーザー本人のIDでメモを保存する（完了条件：本人にだけ反映される）。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.put(f"/v1/teas/{tea.id}/notes", json={"field_name": "rarity", "value": 2})

    assert response.status_code == 204
    assert api.notes.set_calls == [(ME, tea.id, "rarity", "2")]


def test_put_notes_accepts_text_fields(api: NotesApi) -> None:
    # mouthfeel・comment は文字列のまま保存する。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.put(
        f"/v1/teas/{tea.id}/notes", json={"field_name": "comment", "value": "また買いたい"}
    )

    assert response.status_code == 204
    assert api.notes.set_calls == [(ME, tea.id, "comment", "また買いたい")]


def test_put_notes_rejects_unknown_field_name(api: NotesApi) -> None:
    # メモに使えない項目名は422にする。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.put(f"/v1/teas/{tea.id}/notes", json={"field_name": "name", "value": "x"})

    assert response.status_code == 422
    assert api.notes.set_calls == []


def test_put_notes_rejects_value_out_of_range(api: NotesApi) -> None:
    # 項目に対して値が不正なら422にする。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.put(f"/v1/teas/{tea.id}/notes", json={"field_name": "rarity", "value": 9})

    assert response.status_code == 422
    assert api.notes.set_calls == []


def test_put_notes_of_others_private_tea_is_404(api: NotesApi) -> None:
    # 他人の専用茶葉には404を返す。
    tea = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    api.teas.add(tea)

    response = api.client.put(f"/v1/teas/{tea.id}/notes", json={"field_name": "rarity", "value": 2})

    assert response.status_code == 404
    assert api.notes.set_calls == []


def test_put_notes_of_unknown_tea_is_404(api: NotesApi) -> None:
    # 存在しない茶葉には404を返す。
    response = api.client.put(
        f"/v1/teas/{uuid4()}/notes", json={"field_name": "rarity", "value": 2}
    )

    assert response.status_code == 404
    assert api.notes.set_calls == []


def test_delete_notes_removes_the_field_for_the_authenticated_user(api: NotesApi) -> None:
    # 認証済みユーザー本人のメモを消す。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.delete(f"/v1/teas/{tea.id}/notes/rarity")

    assert response.status_code == 204
    assert api.notes.delete_calls == [(ME, tea.id, "rarity")]


def test_delete_notes_rejects_unknown_field_name(api: NotesApi) -> None:
    # メモに使えない項目名は422にする。
    tea = make_tea(name="キーマン", owner_user_id=None)
    api.teas.add(tea)

    response = api.client.delete(f"/v1/teas/{tea.id}/notes/name")

    assert response.status_code == 422
    assert api.notes.delete_calls == []


def test_delete_notes_of_others_private_tea_is_404(api: NotesApi) -> None:
    # 他人の専用茶葉には404を返す。
    tea = make_tea(name="他人のブレンド", owner_user_id=OTHER)
    api.teas.add(tea)

    response = api.client.delete(f"/v1/teas/{tea.id}/notes/rarity")

    assert response.status_code == 404
    assert api.notes.delete_calls == []


def test_notes_endpoints_require_authentication() -> None:
    # Authorization ヘッダーがなければ401を返す。
    test_app = create_app()
    adapter_fields: dict[str, Any] = {
        "teas": lambda _connection: FakeTeaRepository(),
        "notes": lambda _connection: FakeTeaNoteRepository(),
    }
    test_app.state.catalog = CatalogAdapters(**adapter_fields)

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db

    with TestClient(test_app) as client:
        put_response = client.put(
            f"/v1/teas/{uuid4()}/notes", json={"field_name": "rarity", "value": 2}
        )
        delete_response = client.delete(f"/v1/teas/{uuid4()}/notes/rarity")

    assert put_response.status_code == 401
    assert delete_response.status_code == 401
