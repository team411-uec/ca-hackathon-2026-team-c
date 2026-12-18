"""catalog: SakuraTeaInfoCompleter（出口アダプタ、issue #27）。

実際のAI Engineは呼べないため、FakeSakuraAIClientに差し替えて検証する。
"""

from server.modules.catalog.adapters.outbound.sakura_tea_info_completer import (
    SakuraTeaInfoCompleter,
)

from tests.fakes.sakura_ai import FakeSakuraAIClient


# 既知の情報と空欄項目名の両方が、AIへの問い合わせ内容に含まれる
async def test_complete_sends_known_fields_and_blank_field_names_to_the_ai() -> None:
    client = FakeSakuraAIClient(chat_response="{}")
    completer = SakuraTeaInfoCompleter(client, model="qwen3")

    await completer.complete(
        known_fields={"name": "おーいお茶", "form": "leaf"},
        blank_field_names=["origin_country", "liquor_color"],
    )

    messages, model = client.chat_calls[0]
    text = str(messages)
    assert "おーいお茶" in text
    assert "origin_country" in text
    assert "liquor_color" in text
    assert model == "qwen3"


# AIの応答（JSON文字列）をパースし、空欄項目名に含まれるものだけを返す
async def test_complete_returns_only_blank_fields_found_in_the_response() -> None:
    client = FakeSakuraAIClient(chat_response='{"origin_country": "スリランカ"}')
    completer = SakuraTeaInfoCompleter(client, model="qwen3")

    result = await completer.complete(
        known_fields={"name": "t"}, blank_field_names=["origin_country", "liquor_color"]
    )

    assert result == {"origin_country": "スリランカ"}


# AIが空欄項目名に無いキーを返しても、無視される
async def test_complete_ignores_keys_not_in_blank_field_names() -> None:
    client = FakeSakuraAIClient(
        chat_response='{"origin_country": "スリランカ", "name": "勝手に変えた名前"}'
    )
    completer = SakuraTeaInfoCompleter(client, model="qwen3")

    result = await completer.complete(
        known_fields={"name": "t"}, blank_field_names=["origin_country"]
    )

    assert result == {"origin_country": "スリランカ"}
    assert "name" not in result


# AIの応答がJSONとしてパースできない場合、空の辞書を返す
async def test_complete_returns_empty_dict_when_response_is_not_valid_json() -> None:
    client = FakeSakuraAIClient(chat_response="これはJSONではありません")
    completer = SakuraTeaInfoCompleter(client, model="qwen3")

    result = await completer.complete(
        known_fields={"name": "t"}, blank_field_names=["origin_country"]
    )

    assert result == {}
