"""catalog モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from server.modules.catalog.domain.similar_tea import SimilarTea
from server.modules.catalog.domain.tea import NewTea, Tea
from server.shared.db import Connection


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


class ImageStorageError(Exception):
    """写真の保存・署名付きURLの発行が技術的な理由で失敗したときに送出する。"""


class ImageStorage(Protocol):
    """写真を非公開のストレージに保存し、署名付きURLを発行してほしい。"""

    async def save(self, photo: bytes, *, content_type: str) -> str:
        """保存先のパスを返す。呼び出すたびに異なるパスになる。"""
        ...

    async def create_signed_url(self, path: str) -> str:
        """保存した写真の署名付きURLを返す。"""
        ...


class TeaRepository(Protocol):
    """茶葉（teas）を探す・読む・手入力で作ってほしい。"""

    async def search_visible(self, viewer_id: UUID, query: str | None) -> list[Tea]:
        """閲覧者に見える茶葉のうち、名前・メーカー・タグに query が部分一致するものを名前順で返す。

        query が None なら絞り込まない。
        """
        ...

    async def get(self, tea_id: UUID) -> Tea | None:
        """ID で茶葉を返す。なければ None。見える範囲は判定しない。"""
        ...

    async def create_private(self, owner_user_id: UUID, draft: NewTea) -> Tea:
        """owner_user_id 専用の茶葉を作って返す。"""
        ...

    async def find_by_jan(self, jan_code: str) -> Tea | None:
        """共有の茶葉（owner_user_id が NULL）だけを対象に、JAN コードで引く。

        一致が無ければ None。
        """
        ...


@dataclass(frozen=True)
class CatalogAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    設定を読む（I/O が無い）アダプタも、/health が DB なしで動くのと同じ理由で、
    最初に使うときまで作らない「引数の無い関数」にする。
    """

    teas: Callable[[Connection], TeaRepository]
    image_storage: Callable[[], ImageStorage]
