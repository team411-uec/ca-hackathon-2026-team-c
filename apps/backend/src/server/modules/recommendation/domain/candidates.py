"""新しく試す紅茶の候補選び。"""

from uuid import UUID

from .models import CandidateFeatures as CandidateFeatures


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


def select_exploration_candidate(
    ranked_candidate_ids: list[UUID],
    high_similarity_ids: set[UUID],
) -> UUID | None:
    """類似度上位以外で総合順位が最も高い茶葉を選ぶ。

    Parameters
    ----------
    ranked_candidate_ids : list[UUID]
        総合スコアが高い順に並んだ候補の茶葉 ID。
    high_similarity_ids : set[UUID]
        呼び出し側が類似度上位と判定した茶葉 ID。

    Returns
    -------
    UUID or None
        類似度上位の集合に含まれない最初の候補 ID。該当候補がなければ None。

    Raises
    ------
    TypeError
        引数が指定のリストや集合でないか、UUID 以外の要素を含む場合。
    """
    if not isinstance(ranked_candidate_ids, list) or any(
        not isinstance(tea_id, UUID) for tea_id in ranked_candidate_ids
    ):
        raise TypeError("候補の茶葉 ID（ranked_candidate_ids）は UUID のリストで指定してください")
    if not isinstance(high_similarity_ids, set) or any(
        not isinstance(tea_id, UUID) for tea_id in high_similarity_ids
    ):
        raise TypeError(
            "類似度上位の茶葉 ID（high_similarity_ids）は UUID の集合で指定してください"
        )

    return next(
        (tea_id for tea_id in ranked_candidate_ids if tea_id not in high_similarity_ids), None
    )
