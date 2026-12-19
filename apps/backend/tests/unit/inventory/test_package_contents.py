from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain.package_contents import extract_package_contents


@pytest.mark.parametrize(
    ("name", "description", "expected"),
    [
        ("アールグレイ ５０ｇ", "２０袋入り", (Decimal("50"), 20)),
        ("アッサム 0.05kg", "", (Decimal("50"), None)),
        ("アールグレイ 20袋", "", (None, 20)),
        ("アールグレイ", "香りのよい紅茶", (None, None)),
        ("アールグレイ 50g 20袋", "内容量：100g", (None, 20)),
        ("アールグレイ 20袋", "入数：30袋、内容量：60g", (Decimal("60"), None)),
        ("アールグレイ 20袋", "1袋あたり2g", (None, 20)),
        ("アールグレイ 20袋", "1袋あたり2g、内容量：40g", (Decimal("40"), 20)),
    ],
)
def test_extract_package_contents(name, description, expected):
    # 全体量と入数を個別に抽出し、表記ゆれ・欠損・矛盾・1袋あたりの量を扱う。
    assert extract_package_contents(name, description) == expected


@pytest.mark.parametrize(
    ("name", "description", "expected"),
    [
        pytest.param(
            "アールグレイ", "内容量：五十グラム", (Decimal("50"), None), id="kanji-weight"
        ),
        pytest.param("アールグレイ 二十袋入り", "", (None, 20), id="kanji-count"),
        pytest.param("アールグレイ", "内容量：50グラム", (Decimal("50"), None), id="japanese-unit"),
        pytest.param(
            "アールグレイ 二十袋入り",
            "一袋あたり二グラム、内容量：四十グラム",
            (Decimal("40"), 20),
            id="kanji-per-bag-and-total",
        ),
    ],
)
def test_extract_package_contents_with_japanese_numbers_and_units(name, description, expected):
    # 漢数字とグラム表記を読み取り、1袋あたりの重量と全体量を区別する。
    assert extract_package_contents(name, description) == expected


@given(grams=st.integers(min_value=1, max_value=999_999), count=st.integers(min_value=1))
def test_equivalent_weight_units_preserve_package_contents(grams, count):
    # 商品名と説明文で重量の単位が異なっても、同じ重量なら確定できる。
    kilograms = Decimal(grams).scaleb(-3)

    assert extract_package_contents(f"紅茶 {grams}g {count}袋", f"内容量：{kilograms:f}kg") == (
        Decimal(grams),
        count,
    )
