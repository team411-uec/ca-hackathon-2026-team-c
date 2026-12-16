"""新しく試す紅茶の候補に使う特徴量の型。"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class CandidateFeatures:
    """新しく試す候補1件の、正規化前の特徴量。"""

    tea_id: UUID
    similarity: float
    preference_match: float | None
    rating_influence: float | None

    def __post_init__(self) -> None:
        """候補の特徴量を検証する。

        Raises
        ------
        ValueError
            類似度が欠けているか、入力された値が有限または許容範囲の条件を満たさない場合。
        """
        if self.similarity is None or not -1.0 <= self.similarity <= 1.0:
            raise ValueError("ベクトル類似度（similarity）には -1〜1 の有限値が必要です")
        if self.preference_match is not None and not 0.0 <= self.preference_match <= 1.0:
            raise ValueError("好みとの一致率（preference_match）は 0〜1 の有限値にしてください")
        if self.rating_influence is not None and not -1.0 <= self.rating_influence <= 1.0:
            raise ValueError("星評価の影響（rating_influence）は -1〜1 の有限値にしてください")
