from dataclasses import dataclass
from typing import Literal

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


class InvalidPhotoReadingResponse(ValueError):
    """写真読み取りの応答が下書きの形式に合わない。"""


class PhotoReadingUnavailable(Exception):
    """時間切れ・モデルの提供終了などの技術的な理由で、写真を読み取れなかった。"""


def unwrap_code_fence(response: str) -> str:
    """モデルが JSON をコードブロック（```json ... ```）で囲んで返したとき、中身を取り出す。

    囲まれていなければ、前後の空白を除いてそのまま返す。
    """
    text = response.strip()
    if not (text.startswith("```") and text.endswith("```") and len(text) >= 6):
        return text
    body = text[3:-3]
    first_line, newline, rest = body.partition("\n")
    # 1行目が言語名（json など）だけなら読み飛ばす
    if newline and (not first_line.strip() or first_line.strip().isalpha()):
        body = rest
    return body.strip()


@dataclass(frozen=True)
class PhotoReadingResult:
    """写真読み取りの下書き、上限到達の有無、失敗時の手入力案内。"""

    draft: PackageLabelDraft | WrapperTeaDraft | None
    ai_disabled: bool
    fallback: Literal["manual"] | None = None
