from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.ports import ProductInfo


@pytest.mark.parametrize(
    ("total_grams", "package_count"),
    [
        (Decimal("50"), 20),
        (Decimal("50"), None),
        (None, 20),
        (None, None),
    ],
)
def test_product_info_preserves_available_package_information(total_grams, package_count):
    # 全体量と入数は、一方または両方が不明でも商品情報として保持できる。
    product = ProductInfo(
        name="アールグレイ",
        manufacturer="紅茶メーカー",
        total_grams=total_grams,
        package_count=package_count,
    )

    assert product.name == "アールグレイ"
    assert product.manufacturer == "紅茶メーカー"
    assert product.total_grams == total_grams
    assert product.package_count == package_count


@given(
    name=st.text(min_size=1),
    total_grams=st.decimals(min_value="0.01", places=2, allow_nan=False),
)
def test_product_info_preserves_fractional_weight_without_manufacturer(name, total_grams):
    # メーカーが不明でも、取得済みの商品名と小数の全体量を引き渡せる。
    product = ProductInfo(
        name=name,
        manufacturer=None,
        total_grams=total_grams,
        package_count=None,
    )

    assert product.name == name
    assert product.manufacturer is None
    assert product.total_grams == total_grams


@pytest.mark.parametrize("total_grams", [Decimal("NaN"), Decimal("sNaN")])
def test_product_info_preserves_nan_weight(total_grams):
    # NaN は等値比較できないため、Decimal の表現で種類が保持されることを確認する。
    product = ProductInfo(
        name="アールグレイ",
        manufacturer=None,
        total_grams=total_grams,
        package_count=None,
    )

    assert product.total_grams is not None
    assert product.total_grams.as_tuple() == total_grams.as_tuple()
