"""account モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from server.modules.account.domain.user import User
from server.shared.db import Connection


class UserRepository(Protocol):
    """ユーザー行の取得または初回作成を行うポート。"""

    async def get_or_create_user(self, user_id: UUID) -> User: ...


@dataclass(frozen=True)
class AccountAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``users: Callable[[Connection], UserRepository]``
    """

    users: Callable[[Connection], UserRepository]
