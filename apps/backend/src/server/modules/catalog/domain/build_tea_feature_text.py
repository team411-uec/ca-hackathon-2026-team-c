"""茶葉の説明文テキスト埋め込み（issue #51）に使う、元になる文章の組み立て。"""

from server.modules.catalog.domain.tea import Tea

TEXT_FIELDS = (
    "name",
    "maker",
    "form",
    "flavor_type",
    "flavor_name",
    "origin_country",
    "origin_region",
    "seasonal_flush",
    "mouthfeel",
    "liquor_color",
)


def build_tea_feature_text(tea: Tea) -> str:
    """茶葉の既知の情報から、テキスト埋め込み用の文章を組み立てる。

    値が None の項目は含めない。

    Parameters
    ----------
    tea : Tea
        文章の元になる茶葉。

    Returns
    -------
    str
        既知の項目・tags・description をこの順でつなげた文字列。
    """
    parts = [str(getattr(tea, field)) for field in TEXT_FIELDS if getattr(tea, field) is not None]
    parts.extend(tea.tags)
    if tea.description is not None:
        parts.append(tea.description)
    return " ".join(parts)
