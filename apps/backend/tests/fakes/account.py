"""account モジュールのテスト用repository。"""

from uuid import UUID

from server.modules.account.domain.user import User


class FakeUserRepository:
    """DBを使わず、ユーザー行の作成と再利用を記録する偽repository。"""

    def __init__(self) -> None:
        self.users: dict[UUID, User] = {}
        self.created_user_ids: list[UUID] = []
        self.requested_user_ids: list[UUID] = []

    async def get_or_create_user(self, user_id: UUID) -> User:
        """同じユーザーIDの行を1つだけ作り、以後はその行を返す。"""
        self.requested_user_ids.append(user_id)
        if user_id not in self.users:
            self.users[user_id] = User(id=user_id)
            self.created_user_ids.append(user_id)
        return self.users[user_id]
