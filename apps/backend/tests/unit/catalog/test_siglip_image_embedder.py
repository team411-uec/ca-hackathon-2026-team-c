"""catalog: SiglipImageEmbedder（出口アダプタ、issue #25）。

実際の SigLIP 2 の重み読み込み・推論は、注入する ``infer`` 関数が担う。
ここでは「推論を run_in_threadpool に逃がす」「失敗を ImageEmbeddingError に変換する」という、
アダプタ自身の責務だけを検証する。本物のモデルでの推論結果の妥当性は、
モデルの重みを読み込む別の統合テストで確認する（未着手）。
"""

import threading

import pytest

from server.modules.catalog.adapters.outbound.siglip_image_embedder import (
    SiglipImageEmbedder,
)
from server.modules.catalog.ports import ImageEmbeddingError


async def test_passes_photo_to_infer_and_returns_its_result():
    received = {}

    def infer(photo: bytes) -> list[float]:
        received["photo"] = photo
        return [0.1, 0.2, 0.3]

    embedder = SiglipImageEmbedder(infer=infer)

    result = await embedder.embed(b"photo-bytes")

    assert received["photo"] == b"photo-bytes"
    assert result == [0.1, 0.2, 0.3]


async def test_runs_infer_off_the_main_thread():
    threads: list[threading.Thread] = []

    def infer(photo: bytes) -> list[float]:
        threads.append(threading.current_thread())
        return [0.0]

    embedder = SiglipImageEmbedder(infer=infer)

    await embedder.embed(b"photo-bytes")

    assert threads[0] is not threading.main_thread()


async def test_wraps_infer_failure_as_image_embedding_error():
    def infer(photo: bytes) -> list[float]:
        raise RuntimeError("model crashed")

    embedder = SiglipImageEmbedder(infer=infer)

    with pytest.raises(ImageEmbeddingError):
        await embedder.embed(b"photo-bytes")
