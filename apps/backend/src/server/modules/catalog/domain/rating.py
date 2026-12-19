"""星評価（ratings の1行）の型（docs/spec.md・issue #40）。"""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True)
class Rating:
    """ユーザー・茶葉ごとに1件の星評価。付け直したら上書きする。"""

    user_id: UUID
    tea_id: UUID
    stars: int
    memo: str | None
    updated_at: datetime
