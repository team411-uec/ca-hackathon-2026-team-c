"""inventory: さくらのAI Engine で写真を読む VisionReader のアダプタ（issue #17）。

本物の AI Engine は呼ばず、SakuraAIClient の偽物で確かめる。
"""

import base64

import pytest

# まだないモジュールを直接 import すると ruff がサードパーティと見なして並びが変わるので、
# 親のパッケージから取り出す
from server.modules.inventory.adapters.outbound import sakura_vision_reader
from server.modules.inventory.domain.photo_reading import PhotoReadingUnavailable
from server.modules.inventory.ports import VisionReader
from server.shared.ai_client import SakuraAIError
from tests.fakes.sakura_ai import FakeSakuraAIClient

SakuraVisionReader = sakura_vision_reader.SakuraVisionReader


class FailingSakuraAIClient(FakeSakuraAIClient):
    """呼ぶと、時間切れやモデルの提供終了のような技術的な失敗を起こす偽物。"""

    async def chat(self, messages, *, model):
        self.chat_calls.append((messages, model))
        raise SakuraAIError("model not found")


def _image_urls(messages) -> list[str]:
    (message,) = messages
    return [part["image_url"]["url"] for part in message["content"] if part["type"] == "image_url"]


def _texts(messages) -> list[str]:
    (message,) = messages
    return [part["text"] for part in message["content"] if part["type"] == "text"]


def test_satisfies_vision_reader_port():
    # inventory の VisionReader として渡せる。
    reader: VisionReader = SakuraVisionReader(FakeSakuraAIClient(), model="qwen3-vl")

    assert reader is not None


async def test_returns_model_response_as_is():
    # モデルの応答の文字列を、そのまま返す（形の検査はユースケースが行う）。
    client = FakeSakuraAIClient(chat_response='{"name": "アールグレイ"}')
    reader = SakuraVisionReader(client, model="qwen3-vl")

    response = await reader.read((b"front-photo",), prompt="読み取って")

    assert response == '{"name": "アールグレイ"}'


async def test_sends_prompt_and_every_photo_in_one_user_message():
    # 指示文と、写真を渡した順の画像を、ユーザーの1つのメッセージに入れて指定のモデルに送る。
    client = FakeSakuraAIClient(chat_response="{}")
    reader = SakuraVisionReader(client, model="qwen3-vl")
    photos = (b"front-photo", b"back-photo")

    await reader.read(photos, prompt="読み取って")

    ((messages, model),) = client.chat_calls
    assert model == "qwen3-vl"
    assert messages[0]["role"] == "user"
    assert _texts(messages) == ["読み取って"]
    assert _image_urls(messages) == [
        f"data:image/jpeg;base64,{base64.b64encode(photo).decode()}" for photo in photos
    ]


async def test_technical_failure_becomes_photo_reading_unavailable():
    # 時間切れ・モデルの提供終了などで呼べなかったときは、AI が使えないことを表す例外にする。
    client = FailingSakuraAIClient()
    reader = SakuraVisionReader(client, model="qwen3-vl")

    with pytest.raises(PhotoReadingUnavailable):
        await reader.read((b"front-photo",), prompt="読み取って")

    assert len(client.chat_calls) == 1
