"""shared: さくらのAI Engine（OpenAI互換）への非同期クライアント（issue #15）。

実際には呼べないため、openai SDK 内部のHTTP呼び出しをモックして検証する。
"""

import httpx2
import pytest

from server.shared.ai_client import SakuraAIClient, SakuraAIError


def _client(handler) -> SakuraAIClient:
    return SakuraAIClient(
        base_url="http://example.test/v1",
        api_key="dummy-api-key",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )


def _chat_response(content: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "id": "x",
            "object": "chat.completion",
            "created": 1,
            "model": "m",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
        },
    )


def _embedding_response(vector: list[float]) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "object": "list",
            "model": "m",
            "data": [{"object": "embedding", "index": 0, "embedding": vector}],
            "usage": {"prompt_tokens": 1, "total_tokens": 1},
        },
    )


# chat() は、chat completions API を呼び、応答のcontentを文字列で返す
async def test_chat_returns_the_response_content() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return _chat_response("こんにちは")

    client = _client(handler)

    result = await client.chat([{"role": "user", "content": "こんにちは"}], model="qwen3-vl")

    assert result == "こんにちは"


# chat() は、画像を含む Vision 形式の messages もそのまま渡せる
async def test_chat_accepts_messages_with_image_content() -> None:
    captured = {}

    async def handler(request: httpx2.Request) -> httpx2.Response:
        captured["body"] = request.content
        return _chat_response("写真の説明")

    client = _client(handler)
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "これは何ですか"},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,xxx"}},
            ],
        }
    ]

    result = await client.chat(messages, model="qwen3-vl")

    assert result == "写真の説明"
    assert b"image_url" in captured["body"]


# embed() は、embeddings API を呼び、ベクトルを返す
async def test_embed_returns_a_vector() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return _embedding_response([0.1, 0.2, 0.3])

    client = _client(handler)

    result = await client.embed("説明文", model="multilingual-e5-large")

    assert result == [0.1, 0.2, 0.3]


# API がエラーレスポンスを返したら、SakuraAIError を送出する
async def test_chat_raises_sakura_ai_error_on_api_error() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": {"message": "internal error"}})

    client = _client(handler)

    with pytest.raises(SakuraAIError):
        await client.chat([{"role": "user", "content": "hi"}], model="qwen3-vl")


async def test_embed_raises_sakura_ai_error_on_api_error() -> None:
    async def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(500, json={"error": {"message": "internal error"}})

    client = _client(handler)

    with pytest.raises(SakuraAIError):
        await client.embed("説明文", model="multilingual-e5-large")


# 応答を待つ時間に上限を付ける。openai SDK の既定（10分）のままだと、
# AI が応答しないときにリクエストが長く止まり、手入力への切り替えが遅れる（issue #17）
async def test_chat_waits_at_most_one_minute_for_a_response() -> None:
    captured = {}

    async def handler(request: httpx2.Request) -> httpx2.Response:
        captured["timeout"] = request.extensions["timeout"]
        return _chat_response("ok")

    client = _client(handler)

    await client.chat([{"role": "user", "content": "hi"}], model="qwen3-vl")

    assert 0 < captured["timeout"]["read"] <= 60


# 時間切れになったら、ほかの技術的な失敗と同じく SakuraAIError を送出する。
# ユーザーが待っているので、SDK の自動の再試行はせず1回で諦める（issue #17）
async def test_chat_raises_sakura_ai_error_on_timeout_without_retrying() -> None:
    calls = []

    async def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        raise httpx2.ReadTimeout("timed out", request=request)

    client = _client(handler)

    with pytest.raises(SakuraAIError):
        await client.chat([{"role": "user", "content": "hi"}], model="qwen3-vl")

    assert len(calls) == 1
