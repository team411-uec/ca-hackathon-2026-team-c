"""catalog: さくらのAI Engineによる茶葉の説明文テキスト埋め込み（issue #51）。"""

from typing import Protocol


class _AIEmbedClient(Protocol):
    async def embed(self, text: str, *, model: str) -> list[float]: ...


class SakuraTextEmbedder:
    def __init__(self, client: _AIEmbedClient, *, model: str) -> None:
        self._client = client
        self._model = model

    async def embed(self, text: str) -> list[float]:
        return await self._client.embed(text, model=self._model)
