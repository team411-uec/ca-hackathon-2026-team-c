"""catalog モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from dataclasses import dataclass
from typing import Any, Protocol

from server.modules.catalog.domain.similar_tea import SimilarTea


class ImageEmbeddingError(Exception):
    """画像の埋め込みが技術的な理由（モデル未読み込み・推論失敗・タイムアウトなど）で失敗したときに送出する。"""


class ImageEmbedder(Protocol):
    """写真を類似検索用のベクトルに変換してほしい。"""

    async def embed(self, photo: bytes) -> list[float]:
        """失敗したら ImageEmbeddingError を送出する。"""
        ...


class SimilarTeaFinder(Protocol):
    """ベクトルに近い茶葉を類似度順で返してほしい。"""

    async def find_similar(self, embedding: list[float], *, limit: int) -> list[SimilarTea]: ...


class TeaInfoCompleter(Protocol):
    """新規茶葉の空欄を推定してほしい。"""

    async def complete(
        self, known_fields: dict[str, Any], blank_field_names: list[str]
    ) -> dict[str, Any]:
        """blank_field_names の中で埋められた項目だけを返す。"""
        ...


@dataclass(frozen=True)
class CatalogAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """
