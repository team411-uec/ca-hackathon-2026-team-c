"""共有・専用の茶葉（teas テーブル）。"""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class Tea:
    id: uuid.UUID
    name: str
    maker: str | None
    jan_code: str | None
    form: str
