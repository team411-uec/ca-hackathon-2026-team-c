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


def select_new_tea_candidates(
    candidate_tea_ids: list[UUID],
    owned_tea_ids: set[UUID],
) -> list[UUID]:
    """手持ちの茶葉を候補から除く。

    Parameters
    ----------
    candidate_tea_ids : list[UUID]
        おすすめに使う候補の茶葉 ID。
    owned_tea_ids : set[UUID]
        ユーザーが在庫に持っている茶葉 ID。

    Returns
    -------
    list[UUID]
        在庫に含まれない候補の茶葉 ID。入力順を保つ。
    """
    return [tea_id for tea_id in candidate_tea_ids if tea_id not in owned_tea_ids]


def _mean_score(candidate: CandidateFeatures) -> float:
    """候補の特徴量を 0〜1 にそろえて平均する。

    Parameters
    ----------
    candidate : CandidateFeatures
        ベクトル類似度、好みとの一致率、星評価の影響を持つ茶葉候補。

    Returns
    -------
    float
        0〜1 の平均スコア。好みや星評価が欠けている場合は、値のある項目で平均する。
    """
    scores = [(candidate.similarity + 1.0) / 2.0]
    if candidate.preference_match is not None:
        scores.append(candidate.preference_match)
    if candidate.rating_influence is not None:
        scores.append((candidate.rating_influence + 1.0) / 2.0)
    return sum(scores) / len(scores)


def rank_candidates_by_score(candidates: list[CandidateFeatures]) -> list[UUID]:
    """正規化した特徴量の平均スコアで茶葉候補を順位付けする。

    Parameters
    ----------
    candidates : list[CandidateFeatures]
        茶葉 ID と正規化前の特徴量を持つ候補のリスト。

    Returns
    -------
    list[UUID]
        平均スコアが高い順の茶葉 ID。同点の候補は入力順を保ち、
        入力が空なら空のリストを返す。
    """
    ranked = sorted(candidates, key=_mean_score, reverse=True)
    return [candidate.tea_id for candidate in ranked]
