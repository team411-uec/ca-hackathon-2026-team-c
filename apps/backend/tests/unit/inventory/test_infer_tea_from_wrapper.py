import json
from unittest.mock import AsyncMock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from server.modules.inventory.application.infer_tea_from_wrapper import infer_tea_from_wrapper


async def test_returns_tea_inferred_from_wrapper_photo():
    # 個包装の写真1枚を渡し、推定できた商品名・メーカー・フレーバーを返す。
    photo = b"wrapper-photo"
    reader = AsyncMock()
    reader.read.return_value = json.dumps(
        {"name": "アールグレイ紅茶", "maker": "紅茶店", "flavor_name": "ベルガモット"}
    )

    draft = await infer_tea_from_wrapper(photo, vision_reader=reader)

    assert reader.read.await_count == 1
    assert tuple(reader.read.await_args.args[0]) == (photo,)
    assert draft.name == "アールグレイ紅茶"
    assert draft.maker == "紅茶店"
    assert draft.flavor_name == "ベルガモット"


async def test_returns_only_maker_when_flavor_variants_cannot_be_distinguished():
    # ロゴでメーカーだけ判別できた場合は、商品名とフレーバーを空欄にする。
    reader = AsyncMock()
    reader.read.return_value = json.dumps({"name": None, "maker": "紅茶店", "flavor_name": None})

    draft = await infer_tea_from_wrapper(b"wrapper-photo", vision_reader=reader)

    assert draft.name is None
    assert draft.maker == "紅茶店"
    assert draft.flavor_name is None


@given(
    fields=st.fixed_dictionaries(
        {},
        optional={
            "name": st.sampled_from(("アールグレイ紅茶", "ジャスミン茶")),
            "maker": st.sampled_from(("紅茶店", "茶園")),
            "flavor_name": st.sampled_from(("ベルガモット", "ジャスミン")),
        },
    )
)
async def test_leaves_omitted_fields_unknown(fields):
    # どの項目が欠けていても、応答に含まれる値だけを下書きに反映する。
    reader = AsyncMock()
    reader.read.return_value = json.dumps(fields)

    draft = await infer_tea_from_wrapper(b"wrapper-photo", vision_reader=reader)

    assert draft.name == fields.get("name")
    assert draft.maker == fields.get("maker")
    assert draft.flavor_name == fields.get("flavor_name")


@pytest.mark.parametrize(
    "response",
    [
        '```json\n{"maker": "紅茶店"}\n```',
        '```\n{"maker": "紅茶店"}\n```',
    ],
)
async def test_reads_json_wrapped_in_code_fence(response):
    # モデルが JSON をコードブロックで囲んでも、中の JSON を読む（issue #17）。
    reader = AsyncMock()
    reader.read.return_value = response

    draft = await infer_tea_from_wrapper(b"wrapper-photo", vision_reader=reader)

    assert draft.maker == "紅茶店"
    assert draft.name is None
