from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class PackageLabelDraft:
    """パッケージから読み取った茶葉の下書き。読み取れない項目は空欄とする。"""

    name: str | None = None
    maker: str | None = None
    form: Literal["teabag", "leaf"] | None = None
    net_weight_g: Decimal | None = None
    pieces_per_package: int | None = None
