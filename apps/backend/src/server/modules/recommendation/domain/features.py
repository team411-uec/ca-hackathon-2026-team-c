"""新しく試す紅茶の候補に使う特徴量の計算。"""

from .models import CandidateFeatures as CandidateFeatures

_PREFERENCE_CHOICES = {
    "drink_style": frozenset({"straight", "milk", "lemon", "iced"}),
    "flavor_family": frozenset({"citrus", "floral", "fruity", "spicy", "none"}),
}


def _validate_preference_traits(traits: object, argument: str) -> None:
    """好みの一致率に使う辞書の型と選択肢を検証する。

    Parameters
    ----------
    traits : object
        検証対象の特徴または好み。
    argument : str
        エラーを報告する際に使う引数名。

    Raises
    ------
    TypeError
        辞書、文字列の項目名、文字列の集合のいずれかの型が異なる場合。
    ValueError
        飲み方またはフレーバー系統に仕様外の値が含まれる場合。
    """
    if not isinstance(traits, dict):
        raise TypeError(f"{argument} は辞書で指定してください")

    for category, values in traits.items():
        if not isinstance(category, str):
            raise TypeError(f"{argument} の項目名は文字列で指定してください")
        if not isinstance(values, set) or any(not isinstance(value, str) for value in values):
            raise TypeError(f"{argument} の {category} は文字列の集合で指定してください")
        allowed = _PREFERENCE_CHOICES.get(category)
        if allowed is not None and not values <= allowed:
            raise ValueError(f"{argument} の {category} に選択肢にない値が含まれています")


def calculate_preference_match(
    candidate_traits: dict[str, set[str]],
    preferences: dict[str, set[str]],
) -> float | None:
    """登録された好みのうち、候補と一致する項目の割合を求める。

    Parameters
    ----------
    candidate_traits : dict[str, set[str]]
        項目名ごとにまとめた候補の特徴。
    preferences : dict[str, set[str]]
        項目名ごとにまとめたユーザーの好み。空集合の項目は未指定として扱う。

    Returns
    -------
    float or None
        指定された項目のうち、値が一つ以上一致する項目の割合。好みが未指定なら
        None を返す。

    Raises
    ------
    TypeError
        引数が文字列をキー、文字列の集合を値とする辞書でない場合。
    ValueError
        飲み方またはフレーバー系統に仕様外の値が含まれる場合。
    """
    _validate_preference_traits(candidate_traits, "candidate_traits")
    _validate_preference_traits(preferences, "preferences")

    configured = {category: values for category, values in preferences.items() if values}
    if not configured:
        return None

    matched = sum(
        not values.isdisjoint(candidate_traits.get(category, ()))
        for category, values in configured.items()
    )
    return matched / len(configured)
