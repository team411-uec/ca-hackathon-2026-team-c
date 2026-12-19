from collections.abc import Awaitable, Callable

from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.photo_reading import (
    InvalidPhotoReadingResponse,
    PhotoReadingResult,
    PhotoReadingUnavailable,
)
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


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
        ai_disabled を True にする。モデルの応答が不正なときや、時間切れ・モデルの提供終了で
        読み取れなかったときは fallback を manual にする。
    """
    if not ai_allowed:
        return PhotoReadingResult(draft=None, ai_disabled=True)

    try:
        draft = await read()
    except InvalidPhotoReadingResponse, PhotoReadingUnavailable:
        return PhotoReadingResult(draft=None, ai_disabled=False, fallback="manual")

    return PhotoReadingResult(draft=draft, ai_disabled=False)
