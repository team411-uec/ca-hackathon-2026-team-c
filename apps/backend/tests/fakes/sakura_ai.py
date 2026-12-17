"""SakuraAIClient の偽物。モジュールをまたいで使い回す（issue #15）。"""


class FakeSakuraAIClient:
    def __init__(
        self, *, chat_response: str = "", embed_response: list[float] | None = None
    ) -> None:
        self.chat_response = chat_response
        self.embed_response = embed_response or []
        self.chat_calls: list[tuple[list[dict], str]] = []
        self.embed_calls: list[tuple[str, str]] = []

    async def chat(self, messages: list[dict], *, model: str) -> str:
        self.chat_calls.append((messages, model))
        return self.chat_response

    async def embed(self, text: str, *, model: str) -> list[float]:
        self.embed_calls.append((text, model))
        return self.embed_response
