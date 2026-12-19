"""catalog: SigLIP 2（ONNX、量子化版）による画像埋め込みの実推論（issue #25）。

``onnx-community/siglip2-base-patch16-224-ONNX`` の ``vision_model_int8.onnx`` を使う。
前処理は ``google/siglip2-base-patch16-224`` の preprocessor_config.json に合わせる
（224x224 にリサイズ、1/255 でスケールしたあと平均・標準偏差 0.5 で正規化し [-1, 1] にする）。
"""

import io
from collections.abc import Callable

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from PIL import Image

MODEL_REPO = "onnx-community/siglip2-base-patch16-224-ONNX"
MODEL_FILE = "onnx/vision_model_int8.onnx"
IMAGE_SIZE = 224
IMAGE_MEAN = 0.5
IMAGE_STD = 0.5


def preprocess_image(photo: bytes) -> np.ndarray:
    image = Image.open(io.BytesIO(photo)).convert("RGB")
    image = image.resize((IMAGE_SIZE, IMAGE_SIZE), Image.Resampling.BILINEAR)

    array = np.asarray(image, dtype=np.float32) / 255.0
    array = (array - IMAGE_MEAN) / IMAGE_STD
    # HWC -> CHW、バッチ次元を足す
    array = array.transpose(2, 0, 1)[np.newaxis, ...]
    return np.ascontiguousarray(array, dtype=np.float32)


def load_siglip_vision_infer(*, model_path: str | None = None) -> Callable[[bytes], list[float]]:
    """モデルを読み込み、写真から ``pooler_output``（768 次元）を返す関数を返す。"""
    path = model_path or hf_hub_download(MODEL_REPO, MODEL_FILE)
    session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])

    def infer(photo: bytes) -> list[float]:
        pixel_values = preprocess_image(photo)
        outputs = session.run(["pooler_output"], {"pixel_values": pixel_values})
        pooler_output = outputs[0]
        assert isinstance(pooler_output, np.ndarray)
        return [float(value) for value in pooler_output[0]]

    return infer
