"""さくらのAI Engine（OpenAI互換API）への非同期クライアント（issue #15）。

チャット・VLM（画像入力）・テキスト埋め込みはここで呼べる。
各モジュールが必要とする形のポート（TeaInfoCompleter・VisionReader・TextEmbedder等）は、
このクライアントを使ってモジュールごとに定義する（docs/backend.md の「ポートとアダプタ」）。
"""

from typing import Any, cast

import httpx2
import openai
from openai.types.chat import ChatCompletionMessageParam

# 応答を待つ時間の上限（秒）。ユーザーが待っている間に呼ぶので、SDK の既定（600秒）より短くする
_TIMEOUT_SECONDS = 60.0


class SakuraAIError(Exception):
    """さくらのAI Engineへの呼び出しが技術的な理由で失敗したときに送出する。"""


class SakuraAIClient:
    def __init__(
        self, *, base_url: str, api_key: str, http_client: httpx2.AsyncClient | None = None
    ) -> None:
        # 失敗したらすぐ手入力に切り替えるので、SDK の自動の再試行はしない
        self._client = openai.AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            http_client=http_client,
            timeout=_TIMEOUT_SECONDS,
            max_retries=0,
        )

    async def chat(self, messages: list[dict[str, Any]], *, model: str) -> str:
        """チャット・VLMの呼び出し。画像を含む Vision 形式の messages もそのまま渡せる。"""
        try:
            response = await self._client.chat.completions.create(
                model=model,
                messages=cast("list[ChatCompletionMessageParam]", messages),
                stream=False,
            )
        except openai.APIError as error:
            raise SakuraAIError(str(error)) from error
        content = response.choices[0].message.content
        if content is None:
            return ""
        assert isinstance(content, str)
        return content

    async def embed(self, text: str, *, model: str) -> list[float]:
        try:
            response = await self._client.embeddings.create(model=model, input=text)
        except openai.APIError as error:
            raise SakuraAIError(str(error)) from error
        return response.data[0].embedding
