"""tests/fakes の FakeSakuraAIClient 自体のテスト（issue #15）。"""

from tests.fakes.sakura_ai import FakeSakuraAIClient


# 設定した応答を chat() が返す
async def test_chat_returns_the_configured_response() -> None:
    client = FakeSakuraAIClient(chat_response="こんにちは")

    result = await client.chat([{"role": "user", "content": "hi"}], model="qwen3-vl")

    assert result == "こんにちは"


# 設定した応答を embed() が返す
async def test_embed_returns_the_configured_response() -> None:
    client = FakeSakuraAIClient(embed_response=[0.1, 0.2])

    result = await client.embed("text", model="multilingual-e5-large")

    assert result == [0.1, 0.2]


# 呼び出した引数を記録し、テストから検証できる
async def test_records_chat_and_embed_calls() -> None:
    client = FakeSakuraAIClient()
    messages = [{"role": "user", "content": "hi"}]

    await client.chat(messages, model="qwen3-vl")
    await client.embed("text", model="multilingual-e5-large")

    assert client.chat_calls == [(messages, "qwen3-vl")]
    assert client.embed_calls == [("text", "multilingual-e5-large")]
