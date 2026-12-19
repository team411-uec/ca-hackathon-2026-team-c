"""catalog モジュールが外に求めるもの（ポート）と、main.py が組み立てて渡すアダプタの一式。

ポートは typing.Protocol で書く。外部サービスの名前ではなく、「何をしてほしいか」で名前を付ける。
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from server.modules.catalog.domain.rating import Rating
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


class RatingRepository(Protocol):
    """ユーザー・茶葉ごとに星評価を保存・上書きしてほしい。"""

    async def upsert(self, user_id: UUID, tea_id: UUID, *, stars: int, memo: str | None) -> Rating:
        """ユーザー・茶葉ごとに1件になるよう保存し、保存した評価を返す。"""
        ...


@dataclass(frozen=True)
class CatalogAdapters:
    """出口のアダプタの一式。ポートを足したら、ここにフィールドを足して main.py で組み立てる。

    DB を使うアダプタはリクエストの接続ごとに作るので、
    「接続を受け取ってアダプタを返す関数」を持たせる。
    例: ``teas: Callable[[Connection], TeaRepository]``
    """

    teas: Callable[[Connection], TeaRepository]
    ratings: Callable[[Connection], RatingRepository]
