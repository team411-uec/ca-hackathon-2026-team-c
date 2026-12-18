from dataclasses import dataclass

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


@dataclass(frozen=True)
class PhotoReadingResult:
    """写真から得た下書きと、利用上限により読み取りを省略したかどうか。"""

    draft: PackageLabelDraft | WrapperTeaDraft | None
    ai_disabled: bool
