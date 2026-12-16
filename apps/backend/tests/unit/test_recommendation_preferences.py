"""茶葉候補とユーザーの好みの一致率を検証する。"""

from typing import cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.recommendation.domain.features import calculate_preference_match


# 仕様にある選択肢は、候補と好みの両方で使える。
@pytest.mark.parametrize(
    ("category", "choice"),
    [
        ("drink_style", "straight"),
        ("drink_style", "milk"),
        ("drink_style", "lemon"),
        ("drink_style", "iced"),
        ("flavor_family", "citrus"),
        ("flavor_family", "floral"),
        ("flavor_family", "fruity"),
        ("flavor_family", "spicy"),
        ("flavor_family", "none"),
    ],
)
def test_preference_match_accepts_documented_choices(category: str, choice: str):
    traits = {category: {choice}}

    assert calculate_preference_match(traits, traits) == 1.0


# 仕様外の文字列は、有効な選択肢と一緒に渡されても拒否する。
@pytest.mark.parametrize("argument", ["candidate_traits", "preferences"])
@pytest.mark.parametrize(
    ("category", "allowed_choice", "unsupported_choice"),
    [
        pytest.param("drink_style", "milk", "hot", id="仕様にない飲み方"),
        pytest.param("flavor_family", "citrus", "vanilla", id="仕様にないフレーバー系統"),
    ],
)
def test_preference_match_rejects_unsupported_choices(
    argument: str, category: str, allowed_choice: str, unsupported_choice: str
):
    valid = {category: {allowed_choice}}
    mixed = {category: {allowed_choice, unsupported_choice}}
    candidate_traits = mixed if argument == "candidate_traits" else valid
    preferences = mixed if argument == "preferences" else valid

    with pytest.raises(ValueError, match=category):
        calculate_preference_match(candidate_traits, preferences)


# 全一致・候補の特徴なし・好みなしの境界で、1.0、0.0、None を区別する。
@pytest.mark.parametrize(
    ("candidate_traits", "preferences", "expected"),
    [
        pytest.param(
            {"flavor_family": {"citrus"}, "drink_style": {"milk"}},
            {"flavor_family": {"citrus", "floral"}, "drink_style": {"milk"}},
            1.0,
            id="全項目で一致",
        ),
        pytest.param({}, {"drink_style": {"milk"}}, 0.0, id="候補の特徴が空"),
        pytest.param({"drink_style": {"milk"}}, {}, None, id="好みが空"),
        pytest.param({}, {}, None, id="両方が空"),
    ],
)
def test_preference_match_boundaries(
    candidate_traits: dict[str, set[str]], preferences: dict[str, set[str]], expected: float | None
):
    assert calculate_preference_match(candidate_traits, preferences) == expected


# どちらの引数でも、辞書・文字列のキー・文字列の集合という型の条件を検証する。
@pytest.mark.parametrize("argument", ["candidate_traits", "preferences"])
@pytest.mark.parametrize(
    "input_value",
    [
        pytest.param(None, id="引数が辞書ではない"),
        pytest.param({1: {"milk"}}, id="項目名が文字列ではない"),
        pytest.param({"drink_style": "milk"}, id="項目の値が集合ではない"),
        pytest.param({"drink_style": {1}}, id="集合の要素が文字列ではない"),
    ],
)
def test_preference_match_rejects_incorrect_input_types(argument: str, input_value: object):
    # 型の契約に違反するデータを、実行時検証まで意図的に渡す。
    unchecked = cast("dict[str, set[str]]", input_value)
    valid = {"drink_style": {"milk"}}
    candidate_traits = unchecked if argument == "candidate_traits" else valid
    preferences = unchecked if argument == "preferences" else valid

    with pytest.raises(TypeError, match=argument):
        calculate_preference_match(candidate_traits, preferences)


# 産地・フレーバー系統・飲み方は、どの項目が一致しても同じ割合だけ加算される。
@pytest.mark.parametrize(
    "candidate_traits",
    [
        {"origin": {"インド"}, "flavor_family": {"floral"}, "drink_style": {"straight"}},
        {"origin": {"日本"}, "flavor_family": {"citrus"}, "drink_style": {"straight"}},
        {"origin": {"日本"}, "flavor_family": {"floral"}, "drink_style": {"milk"}},
    ],
)
def test_each_matching_category_contributes_equally(candidate_traits: dict[str, set[str]]):
    preferences = {"origin": {"インド"}, "flavor_family": {"citrus"}, "drink_style": {"milk"}}

    assert calculate_preference_match(candidate_traits, preferences) == pytest.approx(1 / 3)


# 好みがない場合は欠損を返し、登録済みの好みと一致しない場合は 0 を返す。
def test_missing_preferences_and_no_match_have_distinct_results():
    candidate_traits = {"flavor_family": {"floral"}, "drink_style": {"straight"}}

    assert calculate_preference_match(candidate_traits, {"drink_style": set()}) is None
    assert calculate_preference_match(candidate_traits, {"drink_style": {"milk"}}) == 0.0


# 同じ項目で複数の値が一致しても、その項目は1件として数える。
def test_multiple_matches_in_one_category_count_once():
    candidate_traits = {"flavor_family": {"citrus", "floral"}, "drink_style": {"straight"}}
    preferences = {"flavor_family": {"citrus", "floral"}, "drink_style": {"milk"}}

    assert calculate_preference_match(candidate_traits, preferences) == 0.5


# 登録済みの項目のうち、一致した項目の割合が返る。
@given(
    matches=st.dictionaries(
        keys=st.sampled_from(["origin", "flavor_family", "drink_style"]),
        values=st.booleans(),
        min_size=1,
    )
)
def test_match_rate_uses_only_configured_categories(matches: dict[str, bool]):
    choices = {
        "origin": ("インド", "日本"),
        "flavor_family": ("citrus", "floral"),
        "drink_style": ("milk", "straight"),
    }
    preferences = {category: {choices[category][0]} for category in matches}
    candidate_traits = {
        category: {preferred if matches.get(category) else other}
        for category, (preferred, other) in choices.items()
    }

    assert calculate_preference_match(candidate_traits, preferences) == pytest.approx(
        sum(matches.values()) / len(matches)
    )
