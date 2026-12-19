"""さくらのAI Engine の VLM（Qwen3-VL）で写真を読む VisionReader のアダプタ（issue #17）。"""

import base64
from collections.abc import Sequence
from typing import Any, Protocol

from server.modules.inventory.domain.photo_reading import PhotoReadingUnavailable
from server.shared.ai_client import SakuraAIError


class ChatClient(Protocol):
    """チャット（画像入力を含む）を呼べるクライアント。`SakuraAIClient` が満たす。"""

    async def chat(self, messages: list[dict[str, Any]], *, model: str) -> str: ...


class SakuraVisionReader:
    """写真と指示文を1つのメッセージにして VLM に送り、応答の文字列を返す。"""

    def __init__(self, client: ChatClient, *, model: str) -> None:
        self._client = client
        self._model = model

    async def read(self, photos: Sequence[bytes], *, prompt: str) -> str:
        """写真を読み取らせ、モデルの応答をそのまま返す（形の検査はユースケースが行う）。

        Raises
        ------
        PhotoReadingUnavailable
            時間切れ・モデルの提供終了などで AI Engine を呼べなかった場合。
        """
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        content += [
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{base64.b64encode(photo).decode()}"},
            }
            for photo in photos
        ]
        try:
            return await self._client.chat(
                [{"role": "user", "content": content}], model=self._model
            )
        except SakuraAIError as error:
            raise PhotoReadingUnavailable(str(error)) from error
