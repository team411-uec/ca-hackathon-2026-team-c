"""account モジュールのユーザー型。"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class User:
    """認証済みユーザーを表す最小のドメイン型。

    現時点ではGET /meの初回作成とID返却に必要な項目だけを持つ暫定形。
    表示名や好みを返す形はAPI仕様が固まった後に拡張する。
    """

    id: UUID


class UserNotFound(Exception):
    """JWTのユーザーIDに対応するSupabase Authユーザーが存在しない。"""
