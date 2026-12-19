"""POST /v1/registrations/confirm の HTTP のテスト（issue #28）。

DB の代わりに偽の LotRepository と、共有の茶葉を作る偽物（SharedTeaRegistrar）を使う。
写真の保存（tea_images）と説明文の埋め込みは、この issue では扱わない。
"""

import asyncio
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, cast
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from server.main import create_app
from server.modules.inventory.adapters.inbound import http as inventory_http
from server.shared.auth import get_current_user_id
from server.shared.db import Connection, get_db
from tests.fakes.inventory_lots import FakeLotRepository

USER_A = UUID("00000000-0000-4000-8000-00000000000a")
USER_B = UUID("00000000-0000-4000-8000-00000000000b")
SHARED_TEABAG = UUID("00000000-0000-4000-8000-000000000102")
B_PRIVATE_TEA = UUID("00000000-0000-4000-8000-000000000103")


@dataclass
class FakeSharedTeaRegistrar:
    """共有の茶葉を作った体で ID を返し、在庫の偽物にその茶葉を置く。"""

    lots: FakeLotRepository
    calls: list[tuple[UUID, Any]] = field(default_factory=list)
    missing_users: set[UUID] = field(default_factory=set)
    taken_jan_codes: set[str] = field(default_factory=set)

    async def register(self, user_id: UUID, tea: Any) -> UUID:
        self.calls.append((user_id, tea))
        if user_id in self.missing_users:
            from server.modules.inventory.domain.registration import RegistrationOwnerNotFound

            raise RegistrationOwnerNotFound
        if tea.fields.get("jan_code") in self.taken_jan_codes:
            from server.modules.inventory.domain.registration import RegistrationJanCodeTaken

            raise RegistrationJanCodeTaken
        tea_id = uuid4()
        self.lots.put_tea(tea_id, form=tea.fields["form"], name=tea.fields["name"])
        return tea_id


@dataclass
class ConfirmApi:
    client: TestClient
    lots: FakeLotRepository
    registrar: FakeSharedTeaRegistrar
    current_user: dict[str, UUID]


@pytest.fixture
def api() -> Iterator[ConfirmApi]:
    test_app = create_app()
    lots = FakeLotRepository()
    lots.put_tea(SHARED_TEABAG, form="teabag", name="アールグレイ")
    lots.put_tea(B_PRIVATE_TEA, form="leaf", name="Bさん専用", owner=USER_B)
    registrar = FakeSharedTeaRegistrar(lots)
    current_user = {"id": USER_A}

    async def fake_get_db() -> AsyncIterator[Connection]:
        yield cast(Connection, object())

    test_app.dependency_overrides[get_db] = fake_get_db
    test_app.dependency_overrides[get_current_user_id] = lambda: current_user["id"]
    test_app.dependency_overrides[inventory_http.get_adapters] = lambda: SimpleNamespace(
        lots=lambda _connection: lots,
        shared_teas=lambda _connection: registrar,
    )

    with TestClient(
        test_app, backend_options={"loop_factory": asyncio.SelectorEventLoop}
    ) as client:
        yield ConfirmApi(client, lots, registrar, current_user)


NEW_TEA = {"name": "アールグレイ・インペリアル", "form": "teabag", "maker": "紅茶店"}
AI_DRAFT = {"name": "アールグレイ", "form": "teabag", "maker": "紅茶店"}


def _confirm(api: ConfirmApi, body: dict[str, Any]):
    return api.client.post("/v1/registrations/confirm", json=body)


# 選んだ既存の茶葉に在庫を作る。新しい茶葉は作らない。
def test_confirm_with_existing_tea_adds_lot(api: ConfirmApi) -> None:
    response = _confirm(api, {"tea_id": str(SHARED_TEABAG), "count": 20})

    assert response.status_code == 201
    body = response.json()
    assert body["tea_id"] == str(SHARED_TEABAG)
    assert body["total_count"] == 20
    assert api.registrar.calls == []


# 下書きを直した新しい茶葉は、確定した値と下書きを渡して共有の茶葉を作り、その茶葉に在庫を作る。
def test_confirm_with_new_tea_registers_tea_then_adds_lot(api: ConfirmApi) -> None:
    response = _confirm(api, {"new_tea": NEW_TEA, "ai_draft": AI_DRAFT, "count": 10})

    assert response.status_code == 201
    ((user_id, tea),) = api.registrar.calls
    assert user_id == USER_A
    assert tea.fields["name"] == "アールグレイ・インペリアル"
    assert tea.fields["maker"] == "紅茶店"
    assert tea.ai_draft == AI_DRAFT
    body = response.json()
    assert body["tea_name"] == "アールグレイ・インペリアル"
    assert body["total_count"] == 10


# 下書きなし（AI が使えず手入力で埋めた）でも、新しい茶葉を作れる。
def test_confirm_with_new_tea_without_draft(api: ConfirmApi) -> None:
    response = _confirm(api, {"new_tea": NEW_TEA, "count": 10})

    assert response.status_code == 201
    ((_user_id, tea),) = api.registrar.calls
    assert tea.ai_draft == {}


# リーフの新しい茶葉には、POST /lots と同じく g の3項目で在庫を作る。
def test_confirm_with_new_leaf_tea(api: ConfirmApi) -> None:
    body = {
        "new_tea": {"name": "ダージリン", "form": "leaf"},
        "total_g": "50",
        "remaining_ratio": "1",
        "grams_per_cup": "2.5",
    }

    response = _confirm(api, body)

    assert response.status_code == 201
    assert response.json()["remaining_cups"] == 20


# 既存の茶葉と新しい茶葉の、ちょうど一方だけを送る。両方・どちらもないのは 422。
@pytest.mark.parametrize(
    "tea_part",
    [{}, {"tea_id": str(SHARED_TEABAG), "new_tea": NEW_TEA}],
)
def test_confirm_requires_exactly_one_of_tea_id_and_new_tea(
    api: ConfirmApi, tea_part: dict[str, Any]
) -> None:
    response = _confirm(api, {**tea_part, "count": 10})

    assert response.status_code == 422
    assert api.registrar.calls == []
    assert api.lots.lots == {}


# 新しい茶葉の必須項目（名前・形態）が欠けている・空・形態が不正なら 422。
@pytest.mark.parametrize(
    "new_tea",
    [
        {"form": "teabag"},
        {"name": "", "form": "teabag"},
        {"name": "   ", "form": "teabag"},
        {"name": "ウバ"},
        {"name": "ウバ", "form": "powder"},
        {"name": "ウバ", "form": "leaf", "unknown_field": 1},
    ],
)
def test_confirm_rejects_invalid_new_tea(api: ConfirmApi, new_tea: dict[str, Any]) -> None:
    response = _confirm(api, {"new_tea": new_tea, "count": 10})

    assert response.status_code == 422
    assert api.registrar.calls == []


# 見えない茶葉（他人専用・存在しない）を選んだら、POST /lots と同じく 404。
@pytest.mark.parametrize("tea_id", [B_PRIVATE_TEA, uuid4()])
def test_confirm_with_invisible_tea_is_404(api: ConfirmApi, tea_id: UUID) -> None:
    response = _confirm(api, {"tea_id": str(tea_id), "count": 10})

    assert response.status_code == 404
    assert api.lots.lots == {}


# 在庫の入力が茶葉の形態と合わなければ、POST /lots と同じく 422。
def test_confirm_with_lot_input_not_matching_form_is_422(api: ConfirmApi) -> None:
    response = _confirm(api, {"tea_id": str(SHARED_TEABAG), "total_g": "50"})

    assert response.status_code == 422
    assert api.lots.lots == {}


# public.users の行がない（GET /me を呼んでいない）ユーザーは、ほかの作成の API と同じく 401。
def test_confirm_new_tea_without_users_row_is_401(api: ConfirmApi) -> None:
    api.registrar.missing_users.add(USER_A)

    response = _confirm(api, {"new_tea": NEW_TEA, "count": 10})

    assert response.status_code == 401
    assert api.lots.lots == {}


# 新しい茶葉の JAN が、登録済みの共有の茶葉と重なっていたら 409。在庫も作らない。
def test_confirm_new_tea_with_taken_jan_code_is_409(api: ConfirmApi) -> None:
    api.registrar.taken_jan_codes.add("4901234567894")

    response = _confirm(api, {"new_tea": {**NEW_TEA, "jan_code": "4901234567894"}, "count": 10})

    assert response.status_code == 409
    assert api.lots.lots == {}
