"""catalog: SigLIP 2 による画像埋め込みアダプタ（issue #25）。

実際のモデルの重みの読み込みと推論は ``infer`` 関数に切り出し、ここでは注入して使う。
``infer`` は CPU 重めの同期関数を想定し、``run_in_threadpool`` でイベントループから逃がす。
推論に使う SigLIP 2 本体（onnxruntime でのモデル読み込み・前処理・後処理）は、
``infer`` を実装する別のモジュールで用意する（main.py で組み立てて渡す）。
"""

from collections.abc import Callable

from fastapi.concurrency import run_in_threadpool

from server.modules.catalog.ports import ImageEmbeddingError


class SiglipImageEmbedder:
    def __init__(self, infer: Callable[[bytes], list[float]]) -> None:
        self._infer = infer

    async def embed(self, photo: bytes) -> list[float]:
        try:
            return await run_in_threadpool(self._infer, photo)
        except Exception as error:
            raise ImageEmbeddingError(str(error)) from error
