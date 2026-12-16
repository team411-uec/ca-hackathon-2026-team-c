"""catalog: SigLIP 2 の前処理（画像バイト列 → 推論用テンソル、issue #25）。

実際のモデルを読み込まずに済む、純粋な変換部分だけを単体テストで検証する。
google/siglip2-base-patch16-224 の preprocessor_config.json
（do_resize, size=224x224, rescale_factor=1/255, image_mean/std=0.5）に合わせる。
"""

import io

import numpy as np
import pytest
from PIL import Image, UnidentifiedImageError

from server.modules.catalog.adapters.outbound.siglip_onnx_infer import preprocess_image


def _photo_bytes(color: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (32, 32), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_preprocess_image_returns_nchw_float32_tensor():
    array = preprocess_image(_photo_bytes((128, 128, 128)))

    assert array.shape == (1, 3, 224, 224)
    assert array.dtype == np.float32


def test_preprocess_image_rescales_white_pixels_to_one():
    array = preprocess_image(_photo_bytes((255, 255, 255)))

    assert np.allclose(array, 1.0, atol=1e-5)


def test_preprocess_image_rescales_black_pixels_to_minus_one():
    array = preprocess_image(_photo_bytes((0, 0, 0)))

    assert np.allclose(array, -1.0, atol=1e-5)


def test_preprocess_image_raises_on_invalid_bytes():
    with pytest.raises(UnidentifiedImageError):
        preprocess_image(b"not an image")
