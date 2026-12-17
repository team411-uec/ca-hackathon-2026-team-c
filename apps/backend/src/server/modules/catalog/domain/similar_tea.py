"""写真から探した類似茶葉（docs/spec.md の「画像検索」）。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SimilarTea:
    tea_id: str
    score: float
