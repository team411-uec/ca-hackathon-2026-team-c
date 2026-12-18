"""GET /me のユースケース。"""

from uuid import UUID

from server.modules.account.ports import UserRecord, UserRepository


async def get_me(user_id: UUID, users: UserRepository) -> UserRecord:
    """認証済みユーザーを取得し、初回ならrepository経由で作成する。

    DB製品やSQLをこの層に持ち込まず、接続先はUserRepositoryで差し替えられる。
    """
    return await users.get_or_create_user(user_id)
