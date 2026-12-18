"""catalog: SakuraTextEmbedder（出口アダプタ、issue #51）。

実際のAI Engineは呼べないため、FakeSakuraAIClientに差し替えて検証する。
"""

from server.modules.catalog.adapters.outbound.sakura_text_embedder import SakuraTextEmbedder

from tests.fakes.sakura_ai import FakeSakuraAIClient


# テキストとモデル名を embed() にそのまま渡す
async def test_embed_sends_the_text_and_model_to_the_ai() -> None:
    client = FakeSakuraAIClient(embed_response=[0.1, 0.2])
    embedder = SakuraTextEmbedder(client, model="multilingual-e5-large")

    await embedder.embed("おーいお茶 leaf")

    text, model = client.embed_calls[0]
    assert text == "おーいお茶 leaf"
    assert model == "multilingual-e5-large"


# AIが返した埋め込みベクトルをそのまま返す
async def test_embed_returns_the_vector_from_the_ai() -> None:
    client = FakeSakuraAIClient(embed_response=[0.1, 0.2, 0.3])
    embedder = SakuraTextEmbedder(client, model="multilingual-e5-large")

    result = await embedder.embed("おーいお茶 leaf")

    assert result == [0.1, 0.2, 0.3]
