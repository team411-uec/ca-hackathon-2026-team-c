from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


@dataclass(frozen=True)
class PhotoReadingResult:
    """写真から得た下書きと、利用上限により読み取りを省略したかどうか。"""

    draft: PackageLabelDraft | WrapperTeaDraft | None
    ai_disabled: bool


async def read_photo_if_allowed(
    *,
    ai_allowed: bool,
    read: Callable[[], Awaitable[PackageLabelDraft | WrapperTeaDraft]],
) -> PhotoReadingResult:
    """利用上限の判定結果を受け、許可されている場合に写真を読み取る。

    Parameters
    ----------
    ai_allowed : bool
        利用上限の判定で、AI による読み取りが許可されたかどうか。
    read : Callable[[], Awaitable[PackageLabelDraft | WrapperTeaDraft]]
        パッケージまたは個包装の写真を読み取り、下書きを返す処理。

    Returns
    -------
    PhotoReadingResult
        読み取りが許可されていれば下書きを返す。上限到達時は下書きなしで
        ai_disabled を True にする。
    """
    if not ai_allowed:
        return PhotoReadingResult(draft=None, ai_disabled=True)

    return PhotoReadingResult(draft=await read(), ai_disabled=False)
