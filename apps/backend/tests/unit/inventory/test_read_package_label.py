import json
from unittest.mock import AsyncMock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.application.read_package_label import read_package_label


class FakeVisionReader:
    def __init__(self, response):
        self.response = response
        self.received_photos = None

    async def read(self, photos, *, prompt):
        self.received_photos = tuple(photos)
        return json.dumps(self.response)


async def test_reads_printed_fields_from_front_photo():
    # 表面写真1枚から読み取れた項目を下書きに入れ、メーカーは空欄にする。
    photos = (b"front-photo",)
    reader = FakeVisionReader({"name": "アールグレイ", "form": "teabag", "pieces_per_package": 20})

    draft = await read_package_label(photos, vision_reader=reader)

    assert reader.received_photos == photos
    assert draft.name == "アールグレイ"
    assert draft.form == "teabag"
    assert draft.pieces_per_package == 20
    assert draft.maker is None
    assert draft.net_weight_g is None


async def test_uses_back_photo_to_read_net_weight():
    # 裏面写真がある場合は表面と一緒に渡し、印刷された内容量を下書きに入れる。
    photos = (b"front-photo", b"back-photo")
    reader = FakeVisionReader({"maker": "紅茶店", "form": "leaf", "net_weight_g": 50})

    draft = await read_package_label(photos, vision_reader=reader)

    assert reader.received_photos == photos
    assert draft.maker == "紅茶店"
    assert draft.form == "leaf"
    assert draft.net_weight_g == 50
    assert draft.pieces_per_package is None


async def test_rejects_missing_photos_before_calling_vision_reader():
    # 写真が0枚なら読み取りを依頼せず、入力エラーにする。
    reader = FakeVisionReader({})

    with pytest.raises(ValueError, match=r".+"):
        await read_package_label((), vision_reader=reader)

    assert reader.received_photos is None


@given(package_count=st.integers(min_value=1, max_value=100))
async def test_preserves_printed_package_count(package_count):
    # 1〜100袋の範囲で、読み取った入数をそのまま下書きに入れる。
    reader = FakeVisionReader({"pieces_per_package": package_count})

    draft = await read_package_label((b"front-photo",), vision_reader=reader)

    assert draft.pieces_per_package == package_count


@pytest.mark.parametrize(
    "response",
    [
        '```json\n{"name": "アールグレイ", "form": "teabag"}\n```',
        '```\n{"name": "アールグレイ", "form": "teabag"}\n```',
        '  {"name": "アールグレイ", "form": "teabag"}\n',
    ],
)
async def test_reads_json_wrapped_in_code_fence(response):
    # モデルが JSON をコードブロックで囲んだり前後に空白を付けたりしても、中を読む（#17）。
    reader = AsyncMock()
    reader.read.return_value = response

    draft = await read_package_label((b"front-photo",), vision_reader=reader)

    assert draft.name == "アールグレイ"
    assert draft.form == "teabag"
