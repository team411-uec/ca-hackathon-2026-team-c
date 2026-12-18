"""GET /me のユーザー取得・初回作成ユースケースのテスト。"""

import asyncio
from typing import cast
from uuid import UUID

import pytest
from fastapi import HTTPException
from hypothesis import given
from hypothesis import strategies as st

from server.modules.account.adapters.inbound.http import MeResponse, get_me_endpoint
from server.modules.account.application.get_me import get_me
from server.modules.account.domain.user import User, UserNotFound
from server.modules.account.ports import AccountAdapters
from server.shared.db import Connection
from tests.fakes.account import FakeUserRepository


def test_get_me_creates_user_once_then_reuses_existing_user() -> None:
    # 初回アクセスで行を作り、同じIDの再アクセスでは重複作成しない。
    user_id = UUID("d9428888-122b-11e1-b85c-61cd3cbb3210")
    repository = FakeUserRepository()

    first_user = asyncio.run(get_me(user_id, repository))
    second_user = asyncio.run(get_me(user_id, repository))

    assert first_user == User(id=user_id)
    assert second_user is first_user
    assert repository.requested_user_ids == [user_id, user_id]
    assert repository.created_user_ids == [user_id]


@given(user_id=st.uuids())
def test_get_me_uses_authenticated_uuid_as_user_row_id(user_id: UUID) -> None:
    # UUIDの値が何であっても、認証済みIDをそのままrepositoryへ渡す。
    repository = FakeUserRepository()

    user = asyncio.run(get_me(user_id, repository))

    assert user.id == user_id
    assert repository.requested_user_ids == [user_id]
    assert repository.created_user_ids == [user_id]


def test_get_me_endpoint_returns_401_when_supabase_user_was_deleted() -> None:
    # JWTの有効期限内にAuthユーザーが削除され、DBの外部キーで拒否されたとき401にする。
    class MissingUserRepository:
        async def get_or_create_user(self, user_id: UUID) -> User:
            del user_id
            raise UserNotFound

    adapters = AccountAdapters(users=lambda _connection: MissingUserRepository())

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            get_me_endpoint(
                user_id=UUID("d9428888-122b-11e1-b85c-61cd3cbb3210"),
                connection=cast(Connection, object()),
                adapters=adapters,
            )
        )

    assert error.value.status_code == 401
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}


def test_get_me_openapi_response_uses_uuid_schema() -> None:
    # PydanticレスポンスモデルがOpenAPIにUUID型として公開される。
    schema = MeResponse.model_json_schema()

    assert schema["properties"]["id"]["format"] == "uuid"
