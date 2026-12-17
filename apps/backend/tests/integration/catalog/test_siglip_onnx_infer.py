"""catalog: SigLIP 2 の実モデルによる画像埋め込み（issue #25）。

onnx-community/siglip2-base-patch16-224-ONNX の量子化版（vision_model_int8.onnx）を
huggingface_hub でダウンロードし、onnxruntime で実際に推論する。
初回実行時はモデルの取得が走るため、DB の統合テストとは分けて model マーカーを付ける。
"""

import io

import pytest
from PIL import Image

from server.modules.catalog.adapters.outbound.siglip_onnx_infer import load_siglip_vision_infer

pytestmark = pytest.mark.model


def _photo_bytes(color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (32, 32), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_infer_returns_a_768_dimensional_vector():
    infer = load_siglip_vision_infer()

    result = infer(_photo_bytes((255, 0, 0)))

    assert len(result) == 768
    assert all(isinstance(value, float) for value in result)


def test_infer_gives_different_vectors_for_visually_different_photos():
    infer = load_siglip_vision_infer()

    red = infer(_photo_bytes((255, 0, 0)))
    blue = infer(_photo_bytes((0, 0, 255)))

    assert red != blue


def test_infer_is_deterministic_for_the_same_photo():
    infer = load_siglip_vision_infer()
    photo = _photo_bytes((10, 200, 80))

    first = infer(photo)
    second = infer(photo)

    assert first == second
