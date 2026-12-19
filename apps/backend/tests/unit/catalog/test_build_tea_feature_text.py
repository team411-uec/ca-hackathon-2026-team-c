"""catalog: 茶葉の説明文テキスト埋め込み（issue #51）の元になる文章の組み立て。"""

from uuid import uuid4

from server.modules.catalog.domain.build_tea_feature_text import build_tea_feature_text
from server.modules.catalog.domain.tea import Tea


def _tea(
    *,
    maker: str | None = None,
    flavor_name: str | None = None,
    origin_country: str | None = None,
    tags: tuple[str, ...] = (),
    description: str | None = None,
) -> Tea:
    return Tea(
        id=uuid4(),
        owner_user_id=None,
        name="おーいお茶",
        form="leaf",
        maker=maker,
        flavor_name=flavor_name,
        origin_country=origin_country,
        tags=tags,
        description=description,
    )


# 必須項目（name, form）だけが設定されていれば、その2つだけの文字列になる
def test_includes_only_the_required_fields_when_nothing_else_is_set() -> None:
    tea = _tea()

    text = build_tea_feature_text(tea)

    assert text == "おーいお茶 leaf"


# maker・flavor_name・origin_country など、設定済みの項目は文字列に含まれる
def test_includes_values_of_fields_that_are_set() -> None:
    tea = _tea(maker="伊藤園", flavor_name="緑茶", origin_country="日本")

    text = build_tea_feature_text(tea)

    assert "伊藤園" in text
    assert "緑茶" in text
    assert "日本" in text


# 値が None の項目は、文字列に "None" として混ざらない
def test_does_not_include_the_literal_none_for_unset_fields() -> None:
    tea = _tea()

    text = build_tea_feature_text(tea)

    assert "None" not in text


# tags が設定されていれば、それぞれの値が文字列に含まれる
def test_includes_tags() -> None:
    tea = _tea(tags=("水出し", "ギフト"))

    text = build_tea_feature_text(tea)

    assert "水出し" in text
    assert "ギフト" in text


# description が設定されていれば、文字列の末尾に含まれる
def test_includes_description_at_the_end() -> None:
    tea = _tea(description="さっぱりとした味わいの緑茶です。")

    text = build_tea_feature_text(tea)

    assert text.endswith("さっぱりとした味わいの緑茶です。")
