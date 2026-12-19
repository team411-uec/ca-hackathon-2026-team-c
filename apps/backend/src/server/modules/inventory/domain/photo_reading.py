from dataclasses import dataclass
from typing import Literal

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


class InvalidPhotoReadingResponse(ValueError):
    """写真読み取りの応答が下書きの形式に合わない。"""


@dataclass(frozen=True)
class PhotoReadingResult:
    """写真読み取りの下書き、上限到達の有無、失敗時の手入力案内。"""

    draft: PackageLabelDraft | WrapperTeaDraft | None
    ai_disabled: bool
    fallback: Literal["manual"] | None = None
