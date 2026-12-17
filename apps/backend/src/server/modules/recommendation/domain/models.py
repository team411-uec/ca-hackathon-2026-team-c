"""リコメンドのドメインモデル。"""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class RatedTeaSimilarity:
    """過去に評価した茶葉1件と推薦候補の類似度。

    Attributes
    ----------
    rating : int
        過去の茶葉につけた星評価。1〜3 の整数。
    similarity : float
        過去の茶葉と推薦候補とのコサイン類似度。-1〜1 の有限値。
    """

    rating: int
    similarity: float

    def __post_init__(self) -> None:
        """星評価と類似度を検証する。

        Raises
        ------
        TypeError
            星評価が整数でないか、類似度が数値でない場合。真偽値は受け付けない。
        ValueError
            星評価または類似度が許容範囲外か、類似度が有限でない場合。
        """
        if not isinstance(self.rating, int) or isinstance(self.rating, bool):
            raise TypeError("星評価（rating）は整数で指定してください")
        if not 1 <= self.rating <= 3:
            raise ValueError("星評価（rating）は1〜3で指定してください")
        if not isinstance(self.similarity, (int, float)) or isinstance(self.similarity, bool):
            raise TypeError("コサイン類似度（similarity）は数値で指定してください")
        if not -1.0 <= self.similarity <= 1.0:
            raise ValueError("コサイン類似度（similarity）は-1〜1の有限値で指定してください")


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
