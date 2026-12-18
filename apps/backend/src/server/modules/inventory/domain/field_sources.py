from dataclasses import asdict
from enum import StrEnum

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


class FieldSource(StrEnum):
    """写真から得た下書きの項目の出どころ。"""

    PACKAGE = "package"
    AI_INFERRED = "ai"


def attach_field_sources(draft: PackageLabelDraft | WrapperTeaDraft) -> dict[str, FieldSource]:
    """下書きの種類に応じて、値が入っている項目に出どころを付ける。

    Parameters
    ----------
    draft : PackageLabelDraft | WrapperTeaDraft
        パッケージ記載の読み取り結果、または個包装からの推定結果。

    Returns
    -------
    dict[str, FieldSource]
        None ではない項目名と、その出どころの対応表。
    """
    source = (
        FieldSource.PACKAGE if isinstance(draft, PackageLabelDraft) else FieldSource.AI_INFERRED
    )
    return {field: source for field, value in asdict(draft).items() if value is not None}
