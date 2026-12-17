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
        raise TypeError("ranked_candidate_ids must be a list of UUIDs.")
    if not isinstance(high_similarity_ids, set) or any(
        not isinstance(tea_id, UUID) for tea_id in high_similarity_ids
    ):
        raise TypeError("high_similarity_ids must be a set of UUIDs.")

    return next(
        (tea_id for tea_id in ranked_candidate_ids if tea_id not in high_similarity_ids), None
    )


def recommend_new_teas(
    candidates: list[CandidateFeatures],
    owned_tea_ids: set[UUID],
    *,
    limit: int,
    similarity_top_count: int,
) -> list[UUID]:
    """在庫外の茶葉を順位付けし、外れ枠を含む推薦一覧を作る。

    Parameters
    ----------
    candidates : list[CandidateFeatures]
        茶葉 ID と計算済みの特徴量を持つ候補。同じ ID が複数ある場合は最初を使う。
    owned_tea_ids : set[UUID]
        ユーザーが在庫に持っている茶葉 ID。
    limit : int
        外れ枠を含めた推薦件数の上限。1以上。
    similarity_top_count : int
        在庫外の候補のうち類似度上位とする件数。1以上。同点は入力順で選ぶ。

    Returns
    -------
    list[UUID]
        上限以内の重複しない茶葉 ID。通常枠は総合順位順で、外れ枠があれば末尾に置く。
        在庫外の候補がなければ空のリストを返す。

    Raises
    ------
    TypeError
        候補、在庫 ID または件数の型が不正な場合。
    ValueError
        件数が1未満の場合。
    """
    if not isinstance(candidates, list) or any(
        not isinstance(candidate, CandidateFeatures) or not isinstance(candidate.tea_id, UUID)
        for candidate in candidates
    ):
        raise TypeError("candidates must be a list of CandidateFeatures with UUID tea IDs.")
    if not isinstance(owned_tea_ids, set) or any(
        not isinstance(tea_id, UUID) for tea_id in owned_tea_ids
    ):
        raise TypeError("owned_tea_ids must be a set of UUIDs.")
    for name, count in (("limit", limit), ("similarity_top_count", similarity_top_count)):
        if not isinstance(count, int) or isinstance(count, bool):
            raise TypeError(f"{name} must be an integer.")
        if count < 1:
            raise ValueError(f"{name} must be at least 1.")

    candidates_by_id: dict[UUID, CandidateFeatures] = {}
    for candidate in candidates:
        candidates_by_id.setdefault(candidate.tea_id, candidate)
    eligible_ids = select_new_tea_candidates(list(candidates_by_id), owned_tea_ids)
    eligible = [candidates_by_id[tea_id] for tea_id in eligible_ids]

    ranked_ids = rank_candidates_by_score(eligible)
    by_similarity = sorted(eligible, key=lambda candidate: candidate.similarity, reverse=True)
    high_similarity_ids = {candidate.tea_id for candidate in by_similarity[:similarity_top_count]}
    exploration_id = select_exploration_candidate(ranked_ids, high_similarity_ids)
    if exploration_id is None:
        return ranked_ids[:limit]

    usual_ids = [tea_id for tea_id in ranked_ids if tea_id != exploration_id]
    return [*usual_ids[: limit - 1], exploration_id]
