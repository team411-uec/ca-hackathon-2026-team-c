"""catalog: さくらのAI Engineによる新規茶葉の空欄補完（issue #27）。"""

import json
from typing import Any, Protocol


class _AIChatClient(Protocol):
    async def chat(self, messages: list[dict[str, Any]], *, model: str) -> str: ...


class SakuraTeaInfoCompleter:
    def __init__(self, client: _AIChatClient, *, model: str) -> None:
        self._client = client
        self._model = model

    async def complete(
        self, known_fields: dict[str, Any], blank_field_names: list[str]
    ) -> dict[str, Any]:
        prompt = (
            "あなたは茶葉の専門家です。次の茶葉情報のうち、空欄の項目をわかる範囲で推定してください。\n"
            f"わかっている情報: {known_fields}\n"
            f"埋めてほしい項目: {blank_field_names}\n"
            "JSON形式で、わかる項目だけを返してください。わからない項目は含めないでください。"
        )
        response = await self._client.chat([{"role": "user", "content": prompt}], model=self._model)

        try:
            data = json.loads(response)
        except json.JSONDecodeError:
            return {}
        if not isinstance(data, dict):
            return {}

        return {key: value for key, value in data.items() if key in blank_field_names}
