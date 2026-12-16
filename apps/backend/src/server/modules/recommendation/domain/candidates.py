"""新しく試す紅茶の候補選び。"""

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
        if self.similarity is None or not -1.0 <= self.similarity <= 1.0:
            raise ValueError("ベクトル類似度（similarity）には -1〜1 の有限値が必要です")
        if self.preference_match is not None and not 0.0 <= self.preference_match <= 1.0:
            raise ValueError("好みとの一致率（preference_match）は 0〜1 の有限値にしてください")
        if self.rating_influence is not None and not -1.0 <= self.rating_influence <= 1.0:
            raise ValueError("星評価の影響（rating_influence）は -1〜1 の有限値にしてください")


def select_new_tea_candidates(
    candidate_tea_ids: list[UUID],
    owned_tea_ids: set[UUID],
) -> list[UUID]:
    """手持ちの茶葉を除き、残った候補を元の順序で返す。"""
    return [tea_id for tea_id in candidate_tea_ids if tea_id not in owned_tea_ids]


def _mean_score(candidate: CandidateFeatures) -> float:
    scores = [(candidate.similarity + 1.0) / 2.0]
    if candidate.preference_match is not None:
        scores.append(candidate.preference_match)
    if candidate.rating_influence is not None:
        scores.append((candidate.rating_influence + 1.0) / 2.0)
    return sum(scores) / len(scores)


def rank_candidates_by_score(candidates: list[CandidateFeatures]) -> list[UUID]:
    """利用できる特徴量を正規化し、その平均が高い順に茶葉 ID を返す。"""
    ranked = sorted(candidates, key=_mean_score, reverse=True)
    return [candidate.tea_id for candidate in ranked]
