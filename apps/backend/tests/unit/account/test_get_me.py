"""GET /me のユーザー取得・初回作成ユースケースのテスト。"""

import asyncio
from dataclasses import dataclass
from uuid import UUID

from hypothesis import given
from hypothesis import strategies as st
from server.modules.account.application.get_me import get_me


@dataclass(frozen=True)
class FakeUser:
    """インメモリの偽repositoryが返す最小限のユーザー行。"""

    id: UUID


class FakeUserRepository:
    """DBを使わず、ユーザー行の作成と再利用を記録する偽repository。"""

    def __init__(self) -> None:
        self.users: dict[UUID, FakeUser] = {}
        self.created_user_ids: list[UUID] = []
        self.requested_user_ids: list[UUID] = []

    async def get_or_create_user(self, user_id: UUID) -> FakeUser:
        """同じユーザーIDの行を1つだけ作り、以後はその行を返す。"""
        self.requested_user_ids.append(user_id)
        if user_id not in self.users:
            self.users[user_id] = FakeUser(id=user_id)
            self.created_user_ids.append(user_id)
        return self.users[user_id]


def test_get_me_creates_user_once_then_reuses_existing_user() -> None:
    # 初回アクセスで行を作り、同じIDの再アクセスでは重複作成しない。
    user_id = UUID("d9428888-122b-11e1-b85c-61cd3cbb3210")
    repository = FakeUserRepository()

    first_user = asyncio.run(get_me(user_id, repository))
    second_user = asyncio.run(get_me(user_id, repository))

    assert first_user == FakeUser(id=user_id)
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
