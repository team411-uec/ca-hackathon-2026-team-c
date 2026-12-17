"""茶葉のパッケージ情報（全体量g・個数）。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PackageInfo:
    net_weight_g: float | None
    pieces_per_package: int | None
