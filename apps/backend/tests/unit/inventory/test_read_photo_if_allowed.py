from dataclasses import asdict
from functools import partial
from unittest.mock import AsyncMock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.application import read_photo_if_allowed
from server.modules.inventory.application.infer_tea_from_wrapper import infer_tea_from_wrapper
from server.modules.inventory.application.read_package_label import read_package_label
from server.modules.inventory.domain.package_label import PackageLabelDraft
from server.modules.inventory.domain.photo_reading import PhotoReadingUnavailable
from server.modules.inventory.domain.wrapper_tea import WrapperTeaDraft


async def test_does_not_call_reader_when_ai_is_disabled():
    # 上限に達していれば読み取りを一度も呼ばず、手入力へ進める結果を返す。
    read = AsyncMock()

    result = await read_photo_if_allowed(ai_allowed=False, read=read)

    read.assert_not_called()
    assert result.draft is None
    assert result.ai_disabled is True
    assert asdict(result).get("fallback") is None


@pytest.mark.parametrize(
    "draft",
    [PackageLabelDraft(name="アールグレイ"), WrapperTeaDraft(maker="紅茶店")],
)
async def test_calls_reader_once_and_returns_its_draft_when_allowed(draft):
    # 許可されていれば、どちらの読み取りも一度だけ実行し、得られた下書きを返す。
    read = AsyncMock(return_value=draft)

    result = await read_photo_if_allowed(ai_allowed=True, read=read)

    read.assert_awaited_once_with()
    assert result.draft == draft
    assert result.ai_disabled is False
    assert asdict(result).get("fallback") is None


@pytest.mark.parametrize(
    ("reader", "photos"),
    [
        (read_package_label, (b"package-photo",)),
        (infer_tea_from_wrapper, b"wrapper-photo"),
    ],
)
@pytest.mark.parametrize("response", ["not JSON", '{"maker": 42}', "```json\nnot JSON\n```"])
async def test_invalid_vision_response_requests_manual_input(reader, photos, response):
    # JSON が壊れているか項目の型が違う場合は、どちらの写真読み取りも手入力へ進める。
    vision_reader = AsyncMock()
    vision_reader.read.return_value = response
    read = partial(reader, photos, vision_reader=vision_reader)

    result = await read_photo_if_allowed(ai_allowed=True, read=read)

    assert result.draft is None
    assert result.ai_disabled is False
    assert asdict(result).get("fallback") == "manual"


@given(pieces=st.integers(min_value=1, max_value=100))
async def test_preserves_printed_count_in_allowed_reading(pieces):
    # 許可された読み取りが返した入数を、上限判定の処理で変更しない。
    draft = PackageLabelDraft(pieces_per_package=pieces)
    read = AsyncMock(return_value=draft)

    result = await read_photo_if_allowed(ai_allowed=True, read=read)

    assert result.draft == draft


async def test_unavailable_ai_requests_manual_input():
    # 時間切れ・モデルの提供終了で AI を呼べなくても、エラーにせず手入力へ進める（#17）。
    read = AsyncMock(side_effect=PhotoReadingUnavailable("timed out"))

    result = await read_photo_if_allowed(ai_allowed=True, read=read)

    read.assert_awaited_once_with()
    assert result.draft is None
    assert result.ai_disabled is False
    assert asdict(result).get("fallback") == "manual"
