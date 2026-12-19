from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.domain import FieldSource, attach_field_sources
from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


def test_marks_populated_package_fields_as_package_sources():
    # パッケージから読めた文字列と数値に出どころを付け、未取得の項目は除く。
    draft = PackageLabelDraft(name="アールグレイ", form="leaf", net_weight_g=Decimal("50"))

    assert attach_field_sources(draft) == {
        "name": FieldSource.PACKAGE,
        "form": FieldSource.PACKAGE,
        "net_weight_g": FieldSource.PACKAGE,
    }


def test_marks_estimated_wrapper_maker_as_ai_inferred():
    # 個包装からメーカーだけ推定できた場合は、その項目にだけ AI 推定を付ける。
    draft = WrapperTeaDraft(maker="紅茶店")

    assert attach_field_sources(draft) == {"maker": FieldSource.AI_INFERRED}


@pytest.mark.parametrize("draft", [PackageLabelDraft(), WrapperTeaDraft()])
def test_omits_all_fields_when_draft_is_empty(draft):
    # 全項目が空欄なら、出どころの対応表も空になる。
    assert attach_field_sources(draft) == {}


@given(
    fields=st.fixed_dictionaries(
        {},
        optional={
            "name": st.just("アールグレイ"),
            "maker": st.just("紅茶店"),
            "flavor_name": st.just("ベルガモット"),
        },
    )
)
def test_marks_exactly_the_populated_wrapper_fields(fields):
    # 個包装の推定でどの項目が埋まっても、その項目だけに AI 推定を付ける。
    draft = WrapperTeaDraft(**fields)

    assert attach_field_sources(draft) == {field: FieldSource.AI_INFERRED for field in fields}
